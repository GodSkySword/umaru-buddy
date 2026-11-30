import os
import io
import sys
import json
import time
import math
import glob
import fcntl
import random
import socket
import ctypes
import datetime
import threading
import subprocess
import webbrowser
import urllib.parse
from collections import deque
from PIL import Image

if "DISPLAY" not in os.environ:
    xsocks = sorted(glob.glob("/tmp/.X11-unix/X*"))
    os.environ["DISPLAY"] = f":{xsocks[0].split('X')[-1]}" if xsocks else ":0"
if "XAUTHORITY" not in os.environ:
    _xauth_deadline = time.time() + 5.0
    while True:
        xauths = sorted(glob.glob(f"/run/user/{os.getuid()}/xauth_*"))
        if xauths:
            os.environ["XAUTHORITY"] = xauths[0]
            break
        if time.time() >= _xauth_deadline:
            break
        time.sleep(0.5)
os.environ["QT_QPA_PLATFORM"] = "xcb"

def _single_instance_lock_path() -> str:
    runtime_dir = f"/run/user/{os.getuid()}"
    if os.path.isdir(runtime_dir) and os.access(runtime_dir, os.W_OK):
        return os.path.join(runtime_dir, "umaru_buddy.lock")
    return os.path.join(os.path.expanduser("~/Downloads/umaru-buddy"), ".umaru.lock")


_lock_fp = open(_single_instance_lock_path(), "a")
try:
    fcntl.flock(_lock_fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    raise SystemExit(0)

from PyQt6.QtCore import Qt, QTimer, QPoint, QRectF, pyqtSignal
from PyQt6.QtGui import (
    QPixmap, QAction, QCursor, QIcon, QPainter, QPainterPath, QPen, QColor, QBrush
)
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QFrame, QMenu
)
import ai_brain

BASE_DIR = os.path.expanduser("~/Downloads/umaru-buddy")
IMG_DIR = os.path.join(BASE_DIR, "images")
CFG_PATH = os.path.join(BASE_DIR, "config.json")


def _available_screen_geometry():
    screen = QApplication.primaryScreen()
    if screen is None:
        screens = QApplication.screens()
        screen = screens[0] if screens else None
    if screen is None:
        return None
    return screen.availableGeometry()

DIWALI_WINDOWS = [
    (2026, 11, 6, 10), (2027, 10, 27, 31),
    (2028, 10, 15, 19), (2029, 11, 3, 7), (2030, 10, 24, 28)
]

GAME_PROCS = {
    "ppsspp", "retroarch", "steam", "minecraft", "wine", "lutris",
    "heroic", "dolphin-emu", "pcsx2", "scrcpy", "ldplayer"
}

DIALOGUES = {
    "01_sleep": ["Zzz..."],
    "02_groggy_tap": ["5 minute aur sone do... Net aaega tab..hmm"],
    "03_wave": ["Yo! Net aa gaya!"],
    "04_main_psp": [
        "Umarun~! Online ho gayi main, aaj kya plan hai?",
        "Boss fight pause ki hai tumhare liye, jaldi bolo kya kaam hai!",
        "Phir aa gaye disturb karne? Achha chalo, kaam ki baat batao~",
        "Main toh bas chill kar rahi thi, tumhe koi emergency hai kya?"
    ],
    "05_heavy_load": [
        "Itna heavy load mat rakho laptop pe, ab thodi der so jao~",
        "Processor thak gaya hai! Itna load mat do, ab thodi der aaram karo~",
        "RAM bhi bharne wali hai! Extra tabs band karo aur thodi der so jao~"
    ],
    "06_low_battery": [
        "Arre battery khatam hone wali hai! Jaldi charger lagao, warna main bhi so jaungi!!",
        "Emergency!! Charging bilkul khatam hone wali hai—abhi charger lagao jaldi!!"
    ],
    "07_water_break": [
        "Oye! 35 minute ho gaye—thodi der paani pi lo, gala mat sukhao apna!",
        "Main toh apna Cola pi rahi hoon, tum utho aur ek ghoont paani pi lo!",
        "Screen se thodi nazar hatao—ek glass paani pi lo, phir wapas kaam pe lagna~"
    ],
    "08_idle_nap": [
        "Tum kaafi busy lag rahe ho... main yahin cozy hoke thodi der nap le leti hoon~"
    ],
    "09_snack_break": [
        "Oye, pet mein chuhe nahi ab toh poora zoo daud raha hai! Maine toh apna chips aur cola ka stock nikaal liya hai, ab tum bhi screen chhod ke kuch kha lo!",
        "Shaam ho gayi hai aur mera snack mode full power pe on ho chuka hai! Utho aur kuch tasty kha ke aao, main yahin screen ki rakhwali kar rahi hoon!",
        "Lagatar kaam karte-karte tumhara dimag low-power mode mein jaane wala hai! Jaldi se kuch kha-pi lo, phir full speed mein wapas lagte hain!"
    ],
    "10_refuse_nope": [
        "Ehh?! Bilkul nahi! Yeh wala kaam meri lazy-gamer policy ke khilaaf hai, yeh tum khud hi kar lo~",
        "Arre bhai, yeh mere chhote se chibi dimag ke syllabus se bahar hai! Koi mazedaar kaam ho toh batao~",
        "Itna boring kaam dekh kar mujhe phir se neend aane lagi! Aaj mera No-Work Mode full power pe on hai~"
    ],
    "11_gaming_chill": [
        "Oye hoye, lagta hai aaj asli gaming session shuru hone wala hai! Maine bhi apna PSP nikaal liya hai, ab full competition chalega!",
        "Din bhar ke kaam ke baad ab officially mera chill time shuru ho gaya hai! Saari tension side mein rakho aur relax karo~",
        "Taskbar pe aise letne ka alag hi maza hai, bilkul bed jaisa feel aa raha hai! Koi kaam ho toh bata dena~"
    ],
    "12_diwali_festive": [
        "Happy Diwali! Bahar patakhe phoot rahe hain isliye main yahin taskbar pe chill karungi. Mere liye thodi mithai zaroor bacha ke rakhna~",
        "Oye, ghar ki Diwali safai khatam hui kya? Mujhse toh safai nahi hogi, kaam jaldi nipatao aur festive mode on karte hain!",
        "Happy Diwali! Festival ke din bhi laptop khol ke baithe ho, thoda sweet break lo aur Kaju Katli enjoy karo~"
    ],
    "13_beast_victory": [
        "Gaooo! Orange hamster se seedha grey wolf mode mein aa gayi main! Tumne itna mushkil kaam khatam kar liya, aaj toh hum boss ban gaye!",
        "Grrr... aaj mera Beast Mode full power pe activate ho gaya hai! Chalo full energy ke saath attack karte hain!",
        "Awooo! Raat ke 12 bajte hi main grey wolf form mein transform ho jaati hoon! Time pe so bhi jaana warna kal subah nahi uthane wali~"
    ]
}

TAGS = {
    "01_sleep": "Zzz...", "02_groggy": "Huh?!", "03_wave": "ONLINE!",
    "04_main_psp": "CHILL!", "05_heavy_load": "HEAVY!", "06_low_battery": "LOW!",
    "07_water_break": "PAANI!", "08_idle_nap": "Nap~", "09_snack_break": "SNACK!",
    "10_refuse_nope": "NOPE!", "11_gaming_chill": "ONLINE",
    "12_diwali_festive": "DIWALI!", "13_beast_victory": "GAOO!"
}


def start_global_hotkey(trigger_fn):
    def _worker():
        try:
            x11 = ctypes.cdll.LoadLibrary("libX11.so.6")
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
            x11.XDefaultRootWindow.restype = ctypes.c_ulong
            x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            x11.XKeysymToKeycode.restype = ctypes.c_ubyte
            x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            x11.XGrabKey.argtypes = [
                ctypes.c_void_p, ctypes.c_int, ctypes.c_uint,
                ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_int
            ]
            x11.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            err_t = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
            err_cb = err_t(lambda d, e: 0)
            x11.XSetErrorHandler(err_cb)

            io_err_t = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p)
            try:
                _libc = ctypes.CDLL(None)
                _libc.sleep.argtypes = [ctypes.c_uint]
                _libc.sleep.restype = ctypes.c_uint

                def _x_io_error_handler(_dpy):
                    try:
                        _libc.sleep(31536000)
                    except Exception:
                        pass
                    return 0
            except Exception:
                def _x_io_error_handler(_dpy):
                    return 0

            io_err_cb = io_err_t(_x_io_error_handler)
            x11.XSetIOErrorHandler.argtypes = [io_err_t]
            x11.XSetIOErrorHandler.restype = ctypes.c_void_p
            x11.XSetIOErrorHandler(io_err_cb)

            dpy = x11.XOpenDisplay(None)
            if not dpy:
                return
            root = x11.XDefaultRootWindow(dpy)
            kc = x11.XKeysymToKeycode(dpy, 0x0075)
            if not kc:
                return
            for mod in (8, 10, 24, 26):
                x11.XGrabKey(dpy, kc, mod, root, 1, 1, 1)
            ev = ctypes.create_string_buffer(192)
            while True:
                x11.XNextEvent(dpy, ev)
                if int.from_bytes(ev.raw[:4], sys.byteorder) == 2:
                    trigger_fn()
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()


def remove_black_bg(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    w, h = img.size
    pixels = img.load()
    visited = set()
    q = deque()
    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        r, g, b, a = pixels[sx, sy]
        if a > 0 and r < 28 and g < 28 and b < 28:
            q.append((sx, sy))
            visited.add((sx, sy))
    while q:
        x, y = q.popleft()
        pixels[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                r, g, b, a = pixels[nx, ny]
                if a > 0 and r < 28 and g < 28 and b < 28:
                    visited.add((nx, ny))
                    q.append((nx, ny))
    return img


def load_processed_pixmap(pose_key: str, scale: float = 1.0) -> QPixmap:
    path = os.path.join(IMG_DIR, f"{pose_key}.png")
    img = Image.open(path).convert("RGBA")
    if pose_key in ("02_groggy", "03_wave"):
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif pose_key == "06_low_battery":
        w, h = img.size
        img = img.crop((0, 0, w, int(h * 0.92)))
    elif pose_key == "13_beast_victory":
        img = remove_black_bg(img)
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    base_h = 72 if pose_key in ("01_sleep", "02_groggy") else (95 if pose_key == "11_gaming_chill" else 112)
    target_h = max(48, int(base_h * scale))
    w, h = img.size
    new_w = max(1, int(w * (target_h / h)))
    img = img.resize((new_w, target_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    pm = QPixmap()
    pm.loadFromData(buf.getvalue(), "PNG")
    return pm


class MangaCloud(QFrame):
    def __init__(self, parent=None, on_resize=None):
        super().__init__(parent)
        self.on_resize = on_resize
        self.is_dark = False
        self.full_text = ""
        self.char_idx = 0
        self.pulse_phase = False

        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(9, 6, 9, 13)
        self.layout_main.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(4)
        self.dot = QLabel("●")
        self.tag_label = QLabel("ONLINE")
        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self.copy_text)
        header.addWidget(self.dot)
        header.addWidget(self.tag_label)
        header.addStretch()
        header.addWidget(self.copy_btn)
        self.layout_main.addLayout(header)

        self.body_label = QLabel("")
        self.body_label.setWordWrap(True)
        self.body_label.setMaximumWidth(230)
        self.layout_main.addWidget(self.body_label)

        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Pucho, 'cb', 'focus: 25' ya '? search'...")
        self.layout_main.addWidget(self.input_box)

        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self._step_typewriter)

        self.pulse_timer = QTimer(self)
        self.pulse_timer.timeout.connect(self._step_pulse)

        self.apply_theme(False)
        self.setCompactMode("ONLINE")

    def apply_theme(self, dark: bool):
        self.is_dark = dark
        if dark:
            fg, sub_bg, inp_bd, btn_bg = "#F4F4F5", "#1E1E22", "#3F3F46", "#27272A"
        else:
            fg, sub_bg, inp_bd, btn_bg = "#18181B", "#F4F4F5", "#18181B", "#E4E4E7"
        self.dot.setStyleSheet("color: #CE2029; font-size: 9px; background: transparent;")
        self.tag_label.setStyleSheet(f"color: {fg}; font-weight: 800; font-size: 10px; letter-spacing: 0.4px; background: transparent;")
        self.body_label.setStyleSheet(f"color: {fg}; font-size: 10.5px; font-weight: 500; background: transparent;")
        self.copy_btn.setStyleSheet(
            f"QPushButton {{ background: {btn_bg}; color: {fg}; border: 1px solid {inp_bd}; "
            f"border-radius: 5px; padding: 1px 5px; font-size: 8.5px; font-weight: 700; }}"
            f"QPushButton:hover {{ border-color: #CE2029; color: #CE2029; }}"
        )
        self.input_box.setStyleSheet(
            f"QLineEdit {{ background-color: {sub_bg}; color: {fg}; border: 1.5px solid {inp_bd}; "
            f"border-radius: 7px; padding: 3px 6px; font-size: 10px; }}"
            f"QLineEdit:focus {{ border: 1.5px solid #CE2029; }}"
        )
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        box_h = max(18, h - 8)
        tx = min(w - 26, max(22, w - 34))

        fill_col = QColor("#121214") if self.is_dark else QColor("#FFFFFF")
        stroke_col = QColor("#CE2029") if self.is_dark else QColor("#18181B")

        path = QPainterPath()
        path.addRoundedRect(QRectF(1.5, 1.5, w - 3.0, box_h - 1.5), 11, 11)
        tail = QPainterPath()
        tail.moveTo(tx, box_h - 1.0)
        tail.lineTo(tx + 8, h - 1.5)
        tail.lineTo(tx + 14, box_h - 1.0)
        tail.closeSubpath()

        p.fillPath(path.united(tail), QBrush(fill_col))
        p.setPen(QPen(stroke_col, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawRoundedRect(QRectF(1.5, 1.5, w - 3.0, box_h - 1.5), 11, 11)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(fill_col))
        p.drawPolygon([QPoint(int(tx + 1), int(box_h - 2)), QPoint(int(tx + 8), int(h - 2)), QPoint(int(tx + 13), int(box_h - 2))])
        p.setPen(QPen(stroke_col, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPoint(int(tx), int(box_h)), QPoint(int(tx + 8), int(h - 1.5)))
        p.drawLine(QPoint(int(tx + 8), int(h - 1.5)), QPoint(int(tx + 14), int(box_h)))

    def copy_text(self):
        if self.full_text:
            QApplication.clipboard().setText(self.full_text)
            self.copy_btn.setText("Copied!")
            QTimer.singleShot(1400, lambda: self.copy_btn.setText("Copy"))

    def _step_pulse(self):
        self.pulse_phase = not self.pulse_phase
        col = "#FF6B6B" if self.pulse_phase else "#CE2029"
        self.dot.setStyleSheet(f"color: {col}; font-size: 9px; background: transparent;")

    def _step_typewriter(self):
        if self.char_idx >= len(self.full_text):
            self.type_timer.stop()
            return
        self.char_idx = min(len(self.full_text), self.char_idx + 4)
        self.body_label.setText(self.full_text[:self.char_idx])

    def finishTypewriter(self):
        if self.type_timer.isActive():
            self.type_timer.stop()
            self.body_label.setText(self.full_text)

    def setCompactMode(self, tag: str):
        self.type_timer.stop()
        self.pulse_timer.stop()
        self.dot.setStyleSheet("color: #CE2029; font-size: 9px; background: transparent;")
        self.tag_label.setText(tag)
        self.body_label.hide()
        self.input_box.hide()
        self.copy_btn.hide()
        self.setMaximumWidth(125)
        self.adjustSize()

    def setExpandedMode(self, tag: str, text: str, show_input: bool = True, typewriter: bool = True, thinking: bool = False):
        self.type_timer.stop()
        self.full_text = text
        self.tag_label.setText(tag)
        self.copy_btn.setText("Copy")
        self.copy_btn.setVisible(not thinking and len(text) > 18)

        if thinking:
            self.pulse_timer.start(260)
        else:
            self.pulse_timer.stop()
            self.dot.setStyleSheet("color: #CE2029; font-size: 9px; background: transparent;")

        self.body_label.setMinimumSize(0, 0)
        self.body_label.setMaximumSize(230, 16777215)
        self.body_label.setText(text)
        self.body_label.show()
        self.input_box.setVisible(show_input)
        self.setMaximumWidth(250)
        self.adjustSize()
        wrap_h = self.body_label.heightForWidth(230)
        if wrap_h <= 0:
            wrap_h = self.body_label.sizeHint().height()
        self.body_label.setFixedSize(230, wrap_h)

        if typewriter and not thinking and len(text) > 8:
            self.char_idx = 4
            self.body_label.setText(text[:4])
            self.type_timer.start(14)


class UmaruBuddy(QWidget):
    ai_ready = pyqtSignal(str, str)
    hotkey_pressed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowIcon(QIcon(os.path.join(IMG_DIR, "04_main_psp.png")))

        self.cfg = self.load_config()
        self.scale = self.cfg.get("scale", 1.0)
        self.right_margin = self.cfg.get("right_margin", 85)
        self.theme_mode = self.cfg.get("theme", "auto")
        self.pixmaps = {k: load_processed_pixmap(k, self.scale) for k in TAGS.keys()}

        self.current_pose = "01_sleep"
        self.is_online = False
        self.preview_locked = False
        self.breaks_paused_until = 0
        self.focus_end_ts = 0
        self.start_time = time.time()
        self.last_interaction = time.time()
        self.last_tick_ts = time.time()
        self.last_break_time = 0
        self.last_heavy_alert = 0
        self.last_battery_alert = 0
        self.last_meal_slot = ""
        self.last_game_greet = 0
        self.last_midnight_day = -1
        self.next_water_time = time.time() + random.randint(35, 40) * 60
        self.next_banter_time = time.time() + random.randint(18, 25) * 60
        self.prev_cpu_idle = 0
        self.prev_cpu_total = 0
        self.heavy_streak = 0
        self.dragging = False
        self.is_potential_drag = False
        self.press_pos = QCursor.pos()
        self.drag_start_x = 0
        self.drag_start_margin = self.right_margin
        self.chat_history = []
        self._ai_busy = False
        self._ai_lock = threading.Lock()
        self.anim_step = 0
        self.hop_offsets = []

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(6, 6, 6, 0)
        self.root.setSpacing(2)
        self.root.addStretch()

        self.cloud = MangaCloud(self, on_resize=self.position_on_bottom)
        self.cloud.input_box.returnPressed.connect(self.handle_user_input)
        self.root.addWidget(self.cloud, alignment=Qt.AlignmentFlag.AlignLeft)

        self.sprite_label = QLabel(self)
        self.sprite_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.root.addWidget(self.sprite_label, alignment=Qt.AlignmentFlag.AlignRight)

        self.collapse_timer = QTimer(self)
        self.collapse_timer.setSingleShot(True)
        self.collapse_timer.timeout.connect(self.collapse_cloud)

        self.click_count = 0
        self.click_timer = QTimer(self)
        self.click_timer.setSingleShot(True)
        self.click_timer.timeout.connect(self.process_click_action)

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._step_sprite_anim)
        # static grounded posture

        self.focus_timer = QTimer(self)
        self.focus_timer.timeout.connect(self._step_focus_timer)

        self.sys_timer = QTimer(self)
        self.sys_timer.timeout.connect(self.check_system_state)
        self.sys_timer.start(5000)

        self.ai_ready.connect(self.on_ai_reply)
        self.hotkey_pressed.connect(self.on_global_hotkey)
        start_global_hotkey(self.hotkey_pressed.emit)

        self.sync_theme()
        if self.check_internet():
            self.is_online = True
            base = self.get_ambient_pose()
            daily = ai_brain.pop_daily_line(base)
            if daily:
                base, greet = daily
            else:
                greet = DIALOGUES[base][0] if base != "11_gaming_chill" else "Umarun~! Online ho gayi main, aaj kya plan hai?"
            self.set_pose(base, expand_text=greet, collapse_after_ms=9000, show_input=True)
        else:
            self.set_pose("01_sleep", expand_text=None)

    def load_config(self):
        try:
            try:
                os.chmod(CFG_PATH, 0o600)
            except OSError:
                pass
            with open(CFG_PATH) as f:
                return json.load(f)
        except Exception:
            return {"scale": 1.0, "right_margin": 85, "theme": "auto"}

    def save_config(self):
        tmp_path = CFG_PATH + ".tmp"
        try:
            with open(tmp_path, "w") as f:
                json.dump({"scale": self.scale, "right_margin": self.right_margin, "theme": self.theme_mode}, f)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
            os.replace(tmp_path, CFG_PATH)
            try:
                os.chmod(CFG_PATH, 0o600)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def sync_theme(self):
        if self.theme_mode == "dark":
            dark = True
        elif self.theme_mode == "paper":
            dark = False
        else:
            h = datetime.datetime.now().hour
            dark = (h >= 21 or h < 6)
        if dark != self.cloud.is_dark:
            self.cloud.apply_theme(dark)

    def set_theme_mode(self, mode: str):
        self.theme_mode = mode
        self.save_config()
        self.sync_theme()

    def change_scale(self, new_scale: float):
        self.scale = new_scale
        self.save_config()
        self.pixmaps = {k: load_processed_pixmap(k, self.scale) for k in TAGS.keys()}
        self.sprite_label.setPixmap(self.pixmaps[self.current_pose])
        self.position_on_bottom()

    def move_horizontal(self, delta: int):
        avail = _available_screen_geometry()
        if avail is None:
            return
        self.right_margin = max(8, min(avail.width() - self.width() - 8, self.right_margin + delta))
        self.save_config()
        self.position_on_bottom()

    def position_on_bottom(self):
        self.adjustSize()
        avail = _available_screen_geometry()
        if avail is None:
            return
        x = avail.right() - self.width() - self.right_margin
        y = avail.bottom() - self.height() + 1
        self.move(x, y)

    def _active_tag(self, pose_key: str) -> str:
        if self.focus_end_ts > time.time():
            rem = max(0, int(self.focus_end_ts - time.time()))
            return f"FOCUS {rem // 60:02d}:{rem % 60:02d}"
        return TAGS[pose_key]

    def _step_sprite_anim(self):
        if self.hop_offsets:
            off = self.hop_offsets.pop(0)
            self.sprite_label.setContentsMargins(0, 0, 0, off)
            self.position_on_bottom()
            return
        if self.current_pose in ("01_sleep", "08_idle_nap"):
            self.anim_step = (self.anim_step + 1) % 16
            off = 1 if 4 <= self.anim_step <= 11 else 0
            self.sprite_label.setContentsMargins(0, 0, 0, off)
            self.position_on_bottom()
        else:
            self.sprite_label.setContentsMargins(0, 0, 0, 0)

    def set_pose(self, pose_key: str, expand_text: str = None, collapse_after_ms: int = 8000,
                 show_input: bool = False, typewriter: bool = True, thinking: bool = False):
        prev_pose = self.current_pose
        self.current_pose = pose_key
        self.sprite_label.setPixmap(self.pixmaps[pose_key])
        self.setWindowOpacity(0.92 if pose_key in ("01_sleep", "08_idle_nap") else 1.0)
        self.sprite_label.setContentsMargins(0, 0, 0, 0)
        tag = self._active_tag(pose_key)
        if expand_text:
            self.cloud.setExpandedMode(tag, expand_text, show_input=show_input, typewriter=typewriter, thinking=thinking)
            self.collapse_timer.stop()
            if collapse_after_ms > 0 and not self.preview_locked:
                self.collapse_timer.start(collapse_after_ms)
        else:
            self.cloud.setCompactMode(tag)
        self.position_on_bottom()
        QTimer.singleShot(25, self.position_on_bottom)

    def collapse_cloud(self):
        if self.preview_locked:
            return
        if self.current_pose == "02_groggy":
            self.set_pose("01_sleep", expand_text=None)
            return
        if self.current_pose in ("03_wave", "05_heavy_load", "07_water_break", "09_snack_break", "10_refuse_nope", "12_diwali_festive", "13_beast_victory"):
            self.set_pose(self.get_ambient_pose(), expand_text=None)
            return
        self.cloud.setCompactMode(self._active_tag(self.current_pose))
        self.position_on_bottom()


    def start_focus_sprint(self, mins: int = 25):
        mins = max(1, min(180, mins))
        self.focus_end_ts = time.time() + mins * 60
        self.focus_timer.start(1000)
        self.set_pose(
            self.get_ambient_pose(),
            expand_text=f"{mins} minute ka Focus Sprint shuru! Main break alerts hold par rakh rahi hoon, full speed mein kaam karo~",
            collapse_after_ms=6000,
            show_input=True
        )

    def stop_focus_sprint(self):
        self.focus_end_ts = 0
        self.focus_timer.stop()
        self.set_pose(self.get_ambient_pose(), expand_text="Focus sprint rok diya hai! Ab normal chill mode on~", collapse_after_ms=5000, show_input=True)

    def _step_focus_timer(self):
        if self.focus_end_ts <= 0:
            self.focus_timer.stop()
            return
        rem = int(self.focus_end_ts - time.time())
        if rem <= 0:
            self.focus_end_ts = 0
            self.focus_timer.stop()
            self.set_pose(
                "13_beast_victory",
                expand_text="Gaooo! Focus sprint complete! Tumne bina ruke poora session khatam kar liya, ab thoda Cola break banta hai~",
                collapse_after_ms=12000,
                show_input=True
            )
            return
        self.cloud.tag_label.setText(f"FOCUS {rem // 60:02d}:{rem % 60:02d}")
        if not self.cloud.body_label.isVisible():
            self.cloud.adjustSize()
            self.position_on_bottom()

    def on_global_hotkey(self):
        self.last_interaction = time.time()
        self.preview_locked = False
        self.activateWindow()
        self.raise_()
        if self.cloud.body_label.isVisible() and self.cloud.input_box.isVisible():
            self.cloud.finishTypewriter()
            self.cloud.input_box.setFocus(Qt.FocusReason.ShortcutFocusReason)
            return
        base = self.get_ambient_pose() if self.is_online else "02_groggy"
        self.set_pose(base, expand_text="Haan bolo! Kya search ya baat karni hai?", collapse_after_ms=10000, show_input=True)
        self.cloud.input_box.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def check_internet(self) -> bool:
        try:
            has_gw = False
            with open("/proc/net/route") as f:
                for line in f.readlines()[1:]:
                    parts = line.split()
                    if len(parts) > 2 and parts[1] == "00000000":
                        has_gw = True
                        break
            if not has_gw:
                return False
            socket.create_connection(("1.1.1.1", 53), timeout=0.45).close()
            return True
        except OSError:
            return False

    def is_fullscreen_active(self) -> bool:
        try:
            out = subprocess.check_output(["xprop", "-root", "_NET_ACTIVE_WINDOW"], stderr=subprocess.DEVNULL, text=True, timeout=0.5)
            wid = out.strip().split()[-1]
            if wid and wid != "0x0":
                st = subprocess.check_output(["xprop", "-id", wid, "_NET_WM_STATE"], stderr=subprocess.DEVNULL, text=True, timeout=0.5)
                return "_NET_WM_STATE_FULLSCREEN" in st
        except Exception:
            pass
        return False

    def is_game_running(self) -> bool:
        try:
            for pid in os.listdir("/proc"):
                if pid.isdigit():
                    with open(f"/proc/{pid}/comm") as f:
                        name = f.read().strip().lower()
                    if any(g in name for g in GAME_PROCS):
                        return True
        except Exception:
            pass
        return False

    def is_diwali_week(self) -> bool:
        now = datetime.datetime.now()
        for y, m, d1, d2 in DIWALI_WINDOWS:
            if now.year == y and now.month == m and d1 <= now.day <= d2:
                return True
        return False

    def get_ambient_pose(self) -> str:
        if self.is_diwali_week():
            return "12_diwali_festive"
        now = datetime.datetime.now()
        if (now.hour >= 23 or now.hour < 5) and not self.is_game_running():
            return "04_main_psp"
        return "11_gaming_chill"

    def get_cpu_ram(self):
        mem_total, mem_avail = 1, 1
        try:
            with open("/proc/meminfo") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        mem_total = int(line.split()[1])
                    elif line.startswith("MemAvailable:"):
                        mem_avail = int(line.split()[1])
            ram_pct = ((mem_total - mem_avail) / mem_total) * 100
        except Exception:
            ram_pct = 0
        cpu_pct = 0
        try:
            with open("/proc/stat") as f:
                parts = [int(x) for x in f.readline().split()[1:8]]
            idle = parts[3] + parts[4]
            total = sum(parts)
            if self.prev_cpu_total > 0:
                d_total = total - self.prev_cpu_total
                d_idle = idle - self.prev_cpu_idle
                if d_total > 0:
                    cpu_pct = ((d_total - d_idle) / d_total) * 100
            self.prev_cpu_idle = idle
            self.prev_cpu_total = total
        except Exception:
            pass
        return cpu_pct, ram_pct

    def get_battery(self):
        base = "/sys/class/power_supply"
        try:
            for name in os.listdir(base):
                if name.startswith("BAT"):
                    with open(os.path.join(base, name, "capacity")) as f:
                        cap = int(f.read().strip())
                    with open(os.path.join(base, name, "status")) as f:
                        status = f.read().strip()
                    return cap, status
        except Exception:
            pass
        return 100, "Charging"

    def check_system_state(self):
        now_ts = time.time()
        if now_ts - self.last_tick_ts > 30:
            self.last_interaction = now_ts
        self.last_tick_ts = now_ts
        self.sync_theme()
        if self.preview_locked:
            return

        online_now = self.check_internet()
        if not online_now:
            if self.is_online:
                self.is_online = False
                self.set_pose("01_sleep", expand_text=None)
            return

        if online_now and not self.is_online:
            self.is_online = True
            self.last_interaction = time.time()
            self.set_pose("02_groggy", expand_text=None)
            QTimer.singleShot(2000, self._online_step_wave)
            return

        now_ts = time.time()
        now_dt = datetime.datetime.now()
        fullscreen = self.is_fullscreen_active()

        bat_pct, bat_status = self.get_battery()
        if bat_status == "Discharging" and bat_pct <= 20:
            if self.current_pose != "06_low_battery" and (now_ts - self.last_battery_alert > 600):
                self.last_battery_alert = now_ts
                msg = None if fullscreen else DIALOGUES["06_low_battery"][1 if bat_pct <= 12 else 0]
                self.set_pose("06_low_battery", expand_text=msg, collapse_after_ms=9000)
                return
        elif self.current_pose == "06_low_battery" and bat_status != "Discharging":
            self.set_pose(self.get_ambient_pose(), expand_text="Bach gaye! Charging start ho gayi~", collapse_after_ms=4000)
            return

        cpu_pct, ram_pct = self.get_cpu_ram()
        if cpu_pct > 80 or ram_pct > 85:
            self.heavy_streak += 1
            if self.heavy_streak >= 3 and (now_ts - self.last_heavy_alert > 900):
                self.last_heavy_alert = now_ts
                idx = 2 if ram_pct > 85 else (1 if cpu_pct > 80 else 0)
                msg = None if fullscreen else DIALOGUES["05_heavy_load"][idx]
                self.set_pose("05_heavy_load", expand_text=msg, collapse_after_ms=9000)
                return
        else:
            self.heavy_streak = 0

        breaks_allowed = (
            not fullscreen and
            self.focus_end_ts <= now_ts and
            now_ts > self.breaks_paused_until and
            (now_ts - self.start_time > 180) and
            (now_ts - self.last_break_time > 600) and
            self.current_pose in ("04_main_psp", "11_gaming_chill", "12_diwali_festive")
        )

        if breaks_allowed:
            if now_dt.hour == 0 and now_dt.minute < 5 and self.last_midnight_day != now_dt.day:
                self.last_midnight_day = now_dt.day
                self.last_break_time = now_ts
                self.set_pose("13_beast_victory", expand_text=DIALOGUES["13_beast_victory"][2], collapse_after_ms=10000)
                return

            meal_slot = ""
            if now_dt.hour == 13 and 10 <= now_dt.minute <= 45:
                meal_slot = "lunch"
            elif now_dt.hour == 17 and 15 <= now_dt.minute <= 50:
                meal_slot = "snack"
            elif now_dt.hour == 20 and now_dt.minute >= 35:
                meal_slot = "dinner"

            if meal_slot and meal_slot != self.last_meal_slot:
                self.last_meal_slot = meal_slot
                self.last_break_time = now_ts
                self.set_pose("09_snack_break", expand_text=random.choice(DIALOGUES["09_snack_break"]), collapse_after_ms=12000)
                return

            if now_ts >= self.next_water_time:
                self.next_water_time = now_ts + random.randint(35, 40) * 60
                self.last_break_time = now_ts
                self.set_pose("07_water_break", expand_text=random.choice(DIALOGUES["07_water_break"]), collapse_after_ms=10000)
                return

            if now_ts >= self.next_banter_time:
                self.next_banter_time = now_ts + random.randint(18, 25) * 60
                banter = ai_brain.pop_daily_line(self.get_ambient_pose())
                if banter:
                    b_pose, b_text = banter
                    self.last_break_time = now_ts
                    self.set_pose(b_pose, expand_text=b_text, collapse_after_ms=11000, show_input=True)
                    return

        if (now_ts - self.last_interaction > 1200) and self.focus_end_ts <= now_ts and self.current_pose in ("04_main_psp", "11_gaming_chill", "12_diwali_festive"):
            msg = None if fullscreen else DIALOGUES["08_idle_nap"][0]
            self.set_pose("08_idle_nap", expand_text=msg, collapse_after_ms=5000)
        elif self.current_pose in ("04_main_psp", "11_gaming_chill", "12_diwali_festive"):
            target_ambient = self.get_ambient_pose()
            if target_ambient != self.current_pose:
                greet = DIALOGUES[target_ambient][0] if (not fullscreen and now_ts - self.last_game_greet > 3600) else None
                if greet:
                    self.last_game_greet = now_ts
                self.set_pose(target_ambient, expand_text=greet, collapse_after_ms=9000)

    def _online_step_wave(self):
        if not self.is_online:
            return
        self.set_pose("03_wave", expand_text=None)
        QTimer.singleShot(3500, self._online_step_main)

    def _online_step_main(self):
        if not self.is_online:
            return
        self.set_pose(
            self.get_ambient_pose(),
            expand_text="Umarun~! Online ho gayi main, aaj kya plan hai?",
            collapse_after_ms=8000,
            show_input=True
        )


    def handle_user_input(self):
        raw = self.cloud.input_box.text().strip()
        self.cloud.input_box.clear()
        self.last_interaction = time.time()
        self.preview_locked = False
        if not raw:
            return

        low = raw.lower()
        if low == "focus" or low.startswith(("focus:", "focus ")):
            arg = low.replace("focus:", "").replace("focus", "").strip()
            if arg in ("stop", "off", "end", "0"):
                self.stop_focus_sprint()
            else:
                mins = int(arg) if arg.isdigit() else 25
                self.start_focus_sprint(mins)
            return

        if raw.startswith("?") and len(raw) > 1:
            q = urllib.parse.quote_plus(raw[1:].strip())
            self.set_pose(self.get_ambient_pose(), expand_text="Google pe dhundh rahi hoon, browser dekho~", collapse_after_ms=5000, show_input=False)
            webbrowser.open(f"https://www.google.com/search?q={q}")
            return
        if low.startswith(("g:", "search:", "google:")) and ":" in raw:
            q = urllib.parse.quote_plus(raw.split(":", 1)[1].strip())
            self.set_pose(self.get_ambient_pose(), expand_text="Google search khol diya hai~", collapse_after_ms=5000, show_input=False)
            webbrowser.open(f"https://www.google.com/search?q={q}")
            return
        if low.startswith(("yt:", "youtube:")) and ":" in raw:
            q = urllib.parse.quote_plus(raw.split(":", 1)[1].strip())
            self.set_pose("11_gaming_chill", expand_text="YouTube pe search kar rahi hoon! Maze karo~", collapse_after_ms=6000, show_input=False)
            webbrowser.open(f"https://www.youtube.com/results?search_query={q}")
            return
        if low.startswith("ddg:") and len(raw) > 4:
            q = urllib.parse.quote_plus(raw[4:].strip())
            self.set_pose(self.get_ambient_pose(), expand_text="DuckDuckGo pe private search khol diya~", collapse_after_ms=5000, show_input=False)
            webbrowser.open(f"https://duckduckgo.com/?q={q}")
            return
        if low.startswith(("gh:", "github:")) and ":" in raw:
            q = urllib.parse.quote_plus(raw.split(":", 1)[1].strip())
            self.set_pose(self.get_ambient_pose(), expand_text="GitHub repos check kar rahi hoon~", collapse_after_ms=5000, show_input=False)
            webbrowser.open(f"https://github.com/search?q={q}")
            return
        if low.startswith(("http://", "https://")):
            self.set_pose(self.get_ambient_pose(), expand_text="Link browser mein khol diya hai~", collapse_after_ms=4000, show_input=False)
            webbrowser.open(raw)
            return

        if not self.check_internet():
            self.set_pose("02_groggy", expand_text="Net band hai! Pehle Wi-Fi chalu karo tab AI aur search chalega~", collapse_after_ms=4000, show_input=False)
            return

        if low == "diwali":
            self.set_pose("12_diwali_festive", expand_text=random.choice(DIALOGUES["12_diwali_festive"]), collapse_after_ms=12000, show_input=True)
            return

        prompt_to_send = raw
        if low == "cb" or low.startswith(("cb ", "cb:")):
            clip = QApplication.clipboard().text().strip()
            if not clip:
                self.set_pose("10_refuse_nope", expand_text="Clipboard bilkul khali hai! Pehle kuch copy (Ctrl+C) karo phir 'cb' likho~", collapse_after_ms=6000, show_input=True)
                self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)
                return
            extra = raw[2:].lstrip(": ").strip() or "Isko short Hinglish mein samjhao ya agar code/error hai toh direct fix batao:"
            prompt_to_send = f"{extra}\n\n{clip[:1500]}"

        if not self._try_start_ai():
            self.set_pose(self.get_ambient_pose(), expand_text="Ek jawab abhi ban raha hai, thoda ruko~", collapse_after_ms=4000, show_input=True)
            self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)
            return
        self.set_pose(self.get_ambient_pose(), expand_text="Soch rahi hoon... ek second~", collapse_after_ms=15000, show_input=False, typewriter=False, thinking=True)
        try:
            threading.Thread(target=self._run_ai_worker, args=(prompt_to_send,), daemon=True).start()
        except Exception:
            with self._ai_lock:
                self._ai_busy = False
            raise

    def _try_start_ai(self) -> bool:
        with self._ai_lock:
            if self._ai_busy:
                return False
            self._ai_busy = True
            return True

    def _run_ai_worker(self, prompt: str):
        pose, reply = "10_refuse_nope", "Gyaaa! Kuch gadbad ho gayi, dobara try karo~"
        try:
            pose, reply = ai_brain.ask_ai(prompt, self.chat_history, self.get_ambient_pose())
        except Exception:
            pass
        finally:
            with self._ai_lock:
                self._ai_busy = False
        self.ai_ready.emit(pose, reply)

    def on_ai_reply(self, pose: str, reply: str):
        self.last_interaction = time.time()
        self.set_pose(pose, expand_text=reply, collapse_after_ms=14000, show_input=True, typewriter=True, thinking=False)
        self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)

    def start_press_drag(self, event):
        self.cloud.finishTypewriter()
        self.press_pos = event.globalPosition().toPoint()
        self.drag_start_margin = self.right_margin
        self.is_potential_drag = True
        self.dragging = False

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_press_drag(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_press_drag(event)
        elif event.button() == Qt.MouseButton.RightButton:
            cpu_p, ram_p = self.get_cpu_ram()
            bat_p, _ = self.get_battery()
            menu = QMenu(self)

            stat_act = QAction(f"CPU: {int(cpu_p)}% | RAM: {int(ram_p)}% | BAT: {bat_p}%", self)
            stat_act.setEnabled(False)
            menu.addAction(stat_act)
            menu.addSeparator()

            focus_act = QAction("Stop Focus Sprint" if self.focus_end_ts > time.time() else "Start 25m Focus Sprint", self)
            focus_act.triggered.connect(self.stop_focus_sprint if self.focus_end_ts > time.time() else lambda: self.start_focus_sprint(25))
            menu.addAction(focus_act)

            pause_txt = "Resume Breaks" if time.time() < self.breaks_paused_until else "Pause Breaks (1 Hr)"
            pause_act = QAction(pause_txt, self)
            pause_act.triggered.connect(self.toggle_pause_breaks)
            menu.addAction(pause_act)

            pos_sub = menu.addMenu("Theme, Position & Size")
            for lbl, fn in [
                ("Theme: Auto (Day/Night)", lambda: self.set_theme_mode("auto")),
                ("Theme: Manga Paper", lambda: self.set_theme_mode("paper")),
                ("Theme: Obsidian Dark", lambda: self.set_theme_mode("dark")),
                ("Move Left (+60px)", lambda: self.move_horizontal(60)),
                ("Move Right (-60px)", lambda: self.move_horizontal(-60)),
                ("Size: Compact (85%)", lambda: self.change_scale(0.85)),
                ("Size: Normal (100%)", lambda: self.change_scale(1.0)),
                ("Size: Large (120%)", lambda: self.change_scale(1.2)),
            ]:
                a = QAction(lbl, self)
                a.triggered.connect(fn)
                pos_sub.addAction(a)

            test_sub = menu.addMenu("Test All 13 Poses (Locked)")
            for k in TAGS.keys():
                act = QAction(k, self)
                act.triggered.connect(lambda checked, key=k: self.preview_pose(key))
                test_sub.addAction(act)

            menu.addSeparator()
            quit_act = QAction("Close Umaru", self)
            quit_act.triggered.connect(QApplication.instance().quit)
            menu.addAction(quit_act)
            menu.exec(QCursor.pos())

    def register_left_click(self):
        self.click_count += 1
        if self.click_count >= 3:
            self.click_timer.stop()
            self.process_click_action()
        else:
            self.click_timer.start(320)

    def process_click_action(self):
        count = self.click_count
        self.click_count = 0
        self.last_interaction = time.time()
        self.activateWindow()
        self.raise_()

        if count == 2:
            if not self.check_internet():
                self.set_pose("02_groggy", expand_text="Net band hai! Pehle Wi-Fi chalu karo tab YouTube khulega~", collapse_after_ms=4000, show_input=False)
                return
            self.preview_locked = False
            self.set_pose("11_gaming_chill", expand_text="Chalo YouTube open karte hain! Ab thodi der chill aur videos enjoy karte hain~", collapse_after_ms=7000, show_input=False)
            webbrowser.open("https://www.youtube.com")
            return

        if count >= 3:
            if not self.check_internet():
                self.set_pose("02_groggy", expand_text="Net band hai! WhatsApp Web kaise khulega bina internet ke~", collapse_after_ms=4000, show_input=False)
                return
            self.preview_locked = False
            self.set_pose("03_wave", expand_text="WhatsApp Web open kar rahi hoon! Dekhte hain kiska message aaya hai~", collapse_after_ms=6000, show_input=False)
            webbrowser.open("https://web.whatsapp.com")
            return

        if self.preview_locked:
            self.preview_locked = False
            self.set_pose(self.get_ambient_pose(), expand_text="Preview done! Bolo kya kaam hai?", collapse_after_ms=8000, show_input=True)
            self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)
            return

        if not self.is_online or self.current_pose == "01_sleep":
            self.set_pose("02_groggy", expand_text=DIALOGUES["02_groggy_tap"][0], collapse_after_ms=4000, show_input=False)
        elif self.current_pose == "08_idle_nap":
            self.set_pose(self.get_ambient_pose(), expand_text="Arey, aa gaye wapas! Bolo kya kaam hai?", collapse_after_ms=8000, show_input=True)
            self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)
        elif self.current_pose == "10_refuse_nope":
            self.set_pose(self.get_ambient_pose(), expand_text="Achha baba, itna insist kar rahe ho toh kar deti hoon!", collapse_after_ms=7000, show_input=True)
            self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)
        elif self.current_pose == "07_water_break":
            self.set_pose(self.get_ambient_pose(), expand_text="Good! Ab main bhi apna Cola finish karti hoon~", collapse_after_ms=5000, show_input=True)
        elif self.current_pose == "09_snack_break":
            self.set_pose(self.get_ambient_pose(), expand_text="Good! Aaram se kha ke aao, main yahin hoon~", collapse_after_ms=5000, show_input=True)
        else:
            base = self.get_ambient_pose()
            daily = ai_brain.pop_daily_line(base) if self.is_online else None
            if daily:
                base, line = daily
            else:
                line = random.choice(DIALOGUES["04_main_psp"][1:]) if base == "11_gaming_chill" else random.choice(DIALOGUES[base])
            self.set_pose(base, expand_text=line, collapse_after_ms=9000, show_input=True)
            self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)

    def mouseMoveEvent(self, event):
        if self.is_potential_drag:
            dx = event.globalPosition().toPoint().x() - self.press_pos.x()
            if not self.dragging and abs(dx) > 6:
                self.dragging = True
                self.click_timer.stop()
                self.click_count = 0
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            if self.dragging:
                avail = _available_screen_geometry()
                if avail is not None:
                    self.right_margin = max(8, min(avail.width() - self.width() - 8, self.drag_start_margin - dx))
                    self.position_on_bottom()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_potential_drag = False
            if self.dragging:
                self.dragging = False
                self.unsetCursor()
                self.save_config()
            else:
                self.register_left_click()

    def wheelEvent(self, event):
        dy = event.angleDelta().y()
        if dy != 0:
            self.move_horizontal(45 if dy > 0 else -45)

    def toggle_pause_breaks(self):
        if time.time() < self.breaks_paused_until:
            self.breaks_paused_until = 0
        else:
            self.breaks_paused_until = time.time() + 3600

    def preview_pose(self, key: str):
        self.preview_locked = True
        self.activateWindow()
        txt = DIALOGUES["02_groggy_tap"][0] if key == "02_groggy" else DIALOGUES[key][0]
        self.set_pose(key, expand_text=txt, collapse_after_ms=0, show_input=True)
        self.cloud.input_box.setFocus(Qt.FocusReason.MouseFocusReason)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    buddy = UmaruBuddy()
    buddy.show()
    buddy.position_on_bottom()
    sys.exit(app.exec())
