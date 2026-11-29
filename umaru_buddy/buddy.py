"""Frameless buddy window with bottom placement, drag, idle motion and reminders."""

import random
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .config import (
    BOTTOM_MARGIN,
    BUDDY_HEIGHT,
    BUDDY_WIDTH,
    DEFAULT_POSE,
    HYDRATION_INTERVAL_MINUTES,
    IDLE_AFTER_SECONDS,
    JITTER_INTERVAL_MS,
    JITTER_PIXELS,
    LOW_BATTERY_PERCENT,
    REMINDER_CHECK_INTERVAL_MS,
    RIGHT_MARGIN,
    SNACK_INTERVAL_MINUTES,
)
from .shortcuts import BuddyShortcuts
from .speech_cloud import SpeechCloud
from .triggers import AskWorker


class BuddyWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Umaru Buddy")
        self.setFixedSize(BUDDY_WIDTH, BUDDY_HEIGHT)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self._drag_offset: QPoint | None = None
        self._idle_seconds = 0
        self._base_position = QPoint()
        self._worker: AskWorker | None = None

        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setMouseTracking(True)
        self.image.installEventFilter(self)
        self.image.setFixedSize(BUDDY_WIDTH, BUDDY_HEIGHT)
        self.image.setStyleSheet("color: #725326; background: rgba(255, 248, 223, 210); border-radius: 18px;")
        if DEFAULT_POSE.is_file():
            self.image.setPixmap(QPixmap(str(DEFAULT_POSE)).scaled(
                BUDDY_WIDTH, BUDDY_HEIGHT, Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        else:
            self.image.setText("Add Images/001.png\n\nUmaru is waiting for her pose art!")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.image)
        self.cloud = SpeechCloud(self)
        self.place_at_bottom()
        self.shortcuts = BuddyShortcuts(self)

        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self.idle_tick)
        self._idle_timer.start(JITTER_INTERVAL_MS)
        self._reminder_timer = QTimer(self)
        self._reminder_timer.timeout.connect(self.check_reminders)
        self._reminder_timer.start(REMINDER_CHECK_INTERVAL_MS)
        self._hydration_elapsed = 0
        self._snack_elapsed = 0
        self._battery_notified = False
        self.cloud.say("Hi! Drag me anywhere. Ctrl+Alt+S to search; Ctrl+Alt+G to ask me.")

    def place_at_bottom(self) -> None:
        screen = self.screen()
        if screen is None:
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        self.move(area.right() - self.width() - RIGHT_MARGIN, area.bottom() - self.height() - BOTTOM_MARGIN)
        self._base_position = self.pos()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.image and event.type() in (QEvent.MouseMove, QEvent.MouseButtonPress):
            self._idle_seconds = 0
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._idle_seconds = 0
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        self._idle_seconds = 0
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            self._base_position = self.pos()
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None

    def ask_ai(self, prompt: str) -> None:
        if self._worker is not None and self._worker.isRunning():
            self.cloud.say("One question at a time please — I'm still thinking!")
            return
        self.cloud.say("Hmm, let me think…", 30_000)
        self._worker = AskWorker(prompt, self)
        self._worker.answered.connect(lambda answer: self.cloud.say(answer, 15_000))
        self._worker.failed.connect(lambda error: self.cloud.say(f"AI request failed: {error}", 12_000))
        self._worker.start()

    def idle_tick(self) -> None:
        self._idle_seconds += JITTER_INTERVAL_MS // 1000
        if self._idle_seconds >= IDLE_AFTER_SECONDS and self._drag_offset is None:
            dx = random.randint(-JITTER_PIXELS, JITTER_PIXELS)
            dy = random.randint(-JITTER_PIXELS, JITTER_PIXELS)
            self.move(self._base_position + QPoint(dx, dy))

    def check_reminders(self) -> None:
        self._hydration_elapsed += REMINDER_CHECK_INTERVAL_MS
        self._snack_elapsed += REMINDER_CHECK_INTERVAL_MS
        if HYDRATION_INTERVAL_MINUTES and self._hydration_elapsed >= HYDRATION_INTERVAL_MINUTES * 60_000:
            self._hydration_elapsed = 0
            self.cloud.say("Hydration check! Paani break le lo 💧")
        if SNACK_INTERVAL_MINUTES and self._snack_elapsed >= SNACK_INTERVAL_MINUTES * 60_000:
            self._snack_elapsed = 0
            self.cloud.say("Snack break? Thoda stretch bhi kar lo!")
        capacity, status = self._battery_state()
        if capacity is not None and capacity < LOW_BATTERY_PERCENT and status == "discharging" and not self._battery_notified:
            self._battery_notified = True
            self.cloud.say(f"Battery is at {capacity}% — charger laga lo!")
        elif capacity is None or status != "discharging" or capacity >= LOW_BATTERY_PERCENT:
            self._battery_notified = False

    @staticmethod
    def _battery_state() -> tuple[int | None, str | None]:
        base = Path("/sys/class/power_supply")
        for battery in base.glob("BAT*"):
            try:
                capacity = int((battery / "capacity").read_text().strip())
                status = (battery / "status").read_text().strip().lower()
                return capacity, status
            except (OSError, ValueError):
                continue
        return None, None
