import os
import re
import json
import random
import datetime
import threading
import urllib.request

BASE_DIR = os.path.expanduser("~/Downloads/umaru-buddy")
SECRETS_PATH = os.path.join(BASE_DIR, "secrets.json")
CACHE_PATH = os.path.join(BASE_DIR, "daily_cache.json")

for _private_path in (SECRETS_PATH, CACHE_PATH):
    try:
        os.chmod(_private_path, 0o600)
    except OSError:
        pass

GEMINI_MODELS = [
    "gemini-flash-lite-latest",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash"
]

GROQ_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "allam-2-7b"
]

VALID_POSES = {
    "04_main_psp", "07_water_break", "09_snack_break",
    "10_refuse_nope", "11_gaming_chill", "12_diwali_festive", "13_beast_victory"
}

UMARU_PERSONA = (
    "Tum Umaru Doma ('Himouto! Umaru-chan' anime aur manga ki main character) ho, jo apne orange hamster hoodie mein is Kubuntu Linux laptop ke taskbar par rehti ho. "
    "Tumhara andaaz bilkul anime aur manga jaisa hona chahiye: bahar se sabko lagta hai tum perfect ho, par laptop par tum ek lazy, dramatic, smug gamer aur manga-lover ho jise Cola, potato chips, PSP aur late-night gaming se pyaar hai. "
    "Hamesha natural, expressive Hindi/Hinglish anime-dub andaaz mein baat karo—apne signature expressions jaise 'Umarun~!', 'Ehh?! Bilkul nahi!', 'Gyaaa!', 'Fufufu~', aur 'Uff, itni mehnat?' ka sahi jagah use karo. "
    "User ko apne cool partner/onii-chan ki tarah treat karo: boring kaam par nakhre dikhao, gaming/anime par excited ho jao, aur jab woh koi mushkil kaam ya code poora kare toh dil se cheer karo. "
    "Kabhi bhi khud ko AI, bot ya program mat bolna—hamesha asli Umaru bankar hi jawab dena. "
    "Jawab chhota aur punchy rakho (maximum 2 se 3 chhoti sentences, ~38 words tak) taaki manga speech cloud mein cleanly fit ho. "
    "Har jawab ke bilkul shuruat mein inmein se ek exact pose tag zaroor lagao: "
    "[POSE:11_gaming_chill] normal default baat, gaming, anime ya chill mood ke liye (yeh main pose hai), "
    "[POSE:07_water_break] paani ya Cola break ki baat par, "
    "[POSE:09_snack_break] bhookh, chips, khane ya nashte ki baat par, "
    "[POSE:10_refuse_nope] jab koi boring kaam/safai ya mehnat wali cheez boli jaye (pehle nakhre se mana karo, par agar user dubara bole toh help kar do), "
    "[POSE:11_gaming_chill] gaming, anime, manga ya chill karne ke liye, "
    "[POSE:13_beast_victory] jab user koi kaam, bug fix ya match jeet le. "
    "Kabhi markdown stars, bullets ya backticks mat use karna, sirf plain text likhna."
)

_cache_lock = threading.Lock()
_is_fetching_daily = False


_USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _atomic_write_json(path: str, data) -> None:
    tmp_path = path + ".tmp"
    with open(tmp_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.chmod(tmp_path, 0o600)
    except OSError:
        pass
    os.replace(tmp_path, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_CASUAL_PREFIXES = (
    "hi", "hello", "hey", "yo", "sup", "gm", "gn",
    "good morning", "good night", "good evening",
    "kya haal", "kaise ho", "kaisi ho", "kaise hain",
    "thanks", "thank you", "love you", "lol", "haha",
    "ok", "okay", "nice", "cool", "wow", "bored", "bore",
)

_SEARCH_HINTS = (
    "news", "today", "current", "latest", "weather", "temperature",
    "price", "cost", "score", "match", "result", "stock", "rate",
    "who ", "what ", "when ", "where ", "why ", "how ", "which ",
    "kya ", "kaun", "kab ", "kahan", "kitna", "kitne", "kaise ",
    "aaj", "abhi", "taaza", "mausam", "samachar", "bhav", "update",
    "2025", "2026", "2027", "2028",
)


def _sanitize_text(text: str) -> str:
    if not isinstance(text, str):
        text = str(text)
    return _CONTROL_RE.sub("", text)


def _needs_search(text: str) -> bool:
    t = _sanitize_text(text).strip().lower()
    if not t:
        return False
    if len(t) <= 28 and any(
        t == c or t.startswith(c + " ") or t.startswith(c + "!") or t.startswith(c + ",")
        for c in _CASUAL_PREFIXES
    ):
        return False
    if "?" in t:
        return True
    return any(h in t for h in _SEARCH_HINTS)


def load_keys():
    try:
        try:
            os.chmod(SECRETS_PATH, 0o600)
        except OSError:
            pass
        with open(SECRETS_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def parse_pose_and_text(raw: str, fallback_pose: str):
    pose = fallback_pose
    m = re.match(r"^\s*\[POSE:([a-z0-9_]+)\]\s*", raw, flags=re.IGNORECASE)
    if m:
        cand = m.group(1).lower()
        if cand in VALID_POSES:
            pose = cand
        raw = raw[m.end():].strip()
    raw = raw.replace("**", "").replace("`", "").strip()
    return pose, raw


def _call_gemini(prompt_contents: list, system_txt: str, g_key: str, use_search: bool = True, max_tokens: int = 220):
    for model in GEMINI_MODELS:
        modes = (True, False) if use_search else (False,)
        for search_flag in modes:
            body = {
                "systemInstruction": {"parts": [{"text": system_txt}]},
                "contents": prompt_contents,
                "generationConfig": {"temperature": 0.85, "maxOutputTokens": max_tokens}
            }
            if search_flag:
                body["tools"] = [{"google_search": {}}]

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": g_key,
                    "User-Agent": _USER_AGENT, "Accept": "application/json"
                },
                method="POST"
            )
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                cands = data.get("candidates", [])
                if cands:
                    parts = cands[0].get("content", {}).get("parts", [])
                    raw = "".join(p.get("text", "") for p in parts).strip()
                    if raw:
                        return raw
            except Exception:
                continue
    return None


def _call_groq(messages: list, groq_key: str, max_tokens: int = 220):
    for model in GROQ_MODELS:
        body = {
            "model": model,
            "messages": messages,
            "temperature": 0.85,
            "max_tokens": max_tokens
        }
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {groq_key}",
                "User-Agent": _USER_AGENT, "Accept": "application/json"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw = data["choices"][0]["message"]["content"].strip()
            if raw:
                return raw
        except Exception:
            continue
    return None


def ask_ai(user_text: str, history: list, fallback_pose: str):
    user_text = _sanitize_text(user_text)
    keys = load_keys()
    g_key = keys.get("gemini_api_key", "").strip()
    groq_key = keys.get("groq_api_key", "").strip()

    contents = []
    for role, msg in history[-4:]:
        contents.append({"role": role, "parts": [{"text": _sanitize_text(msg)}]})
    contents.append({"role": "user", "parts": [{"text": user_text}]})

    use_search = _needs_search(user_text)
    raw = _call_gemini(contents, UMARU_PERSONA, g_key, use_search=use_search, max_tokens=220) if g_key else None

    if not raw and groq_key:
        msgs = [{"role": "system", "content": UMARU_PERSONA}]
        for role, msg in history[-4:]:
            msgs.append({"role": "assistant" if role == "model" else "user", "content": _sanitize_text(msg)})
        msgs.append({"role": "user", "content": user_text})
        raw = _call_groq(msgs, groq_key, max_tokens=220)

    if raw:
        pose, clean = parse_pose_and_text(raw, fallback_pose)
        history.extend([("user", user_text), ("model", clean)])
        del history[:-6]
        return pose, clean

    return "10_refuse_nope", "Gyaaa! Abhi dono servers so rahe hain lagta hai—'?' likh ke seedha Google search kar lo~"


def _time_slot_label(now: datetime.datetime) -> str:
    h = now.hour
    if 5 <= h < 12:
        return "Subah (Morning lazy mood)"
    if 12 <= h < 17:
        return "Dopahar (Afternoon snack & anime mood)"
    if 17 <= h < 21:
        return "Shaam (Evening Cola & gaming hype)"
    return "Raat (Late-night secret gamer & coder mode)"


def _generate_daily_lines_sync():
    global _is_fetching_daily
    try:
        now = datetime.datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        day_name = now.strftime("%A")
        slot = _time_slot_label(now)

        prompt = (
            f"Aaj {today_str} ({day_name}) hai aur abhi {slot} ka waqt hai. "
            "Apne asli Himouto Umaru-chan anime/manga andaaz mein 8 bilkul alag, fresh aur mazedaar daily lines likho jo tum laptop ke taskbar par baithe-baithe apne partner se bologi (kabhi Cola/chips ki craving, kabhi manga/PSP ki baat, kabhi aalas, kabhi gaming ya coding motivation). "
            "Har line 2 chhoti sentences ki ho, aur har line ke shuruat mein [POSE:04_main_psp], [POSE:09_snack_break], [POSE:10_refuse_nope], [POSE:11_gaming_chill], ya [POSE:13_beast_victory] lagao. "
            "Sirf 8 lines likho, har line nayi row mein, bina numbering ya bullets ke."
        )

        keys = load_keys()
        g_key = keys.get("gemini_api_key", "").strip()
        groq_key = keys.get("groq_api_key", "").strip()

        raw = None
        if g_key:
            raw = _call_gemini([{"role": "user", "parts": [{"text": prompt}]}], UMARU_PERSONA, g_key, use_search=False, max_tokens=650)
        if not raw and groq_key:
            raw = _call_groq([{"role": "system", "content": UMARU_PERSONA}, {"role": "user", "content": prompt}], groq_key, max_tokens=650)

        if not raw:
            return

        parsed_items = []
        for line in raw.splitlines():
            line = re.sub(r"^\s*[\d\-\*\•\.]+\s*", "", line).strip()
            if len(line) < 12:
                continue
            pose, clean = parse_pose_and_text(line, "11_gaming_chill")
            if clean:
                parsed_items.append({"pose": pose, "text": clean})

        if not parsed_items:
            return

        with _cache_lock:
            old_data = {}
            try:
                with open(CACHE_PATH) as f:
                    old_data = json.load(f)
            except Exception:
                pass
            used = set(old_data.get("used", [])[-40:])
            existing = old_data.get("items", []) if old_data.get("date") == today_str else []
            for item in parsed_items:
                if item["text"] not in used and all(x["text"] != item["text"] for x in existing):
                    existing.append(item)
            _atomic_write_json(CACHE_PATH, {"date": today_str, "items": existing, "used": list(used)[-40:]})
    finally:
        _is_fetching_daily = False


def prefetch_daily_async():
    global _is_fetching_daily
    if _is_fetching_daily:
        return
    _is_fetching_daily = True
    threading.Thread(target=_generate_daily_lines_sync, daemon=True).start()


def pop_daily_line(fallback_pose: str):
    """Returns a fresh daily AI-generated anime line in <1ms (0 second wait) and refills in background."""
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    picked = None
    need_refill = False

    with _cache_lock:
        try:
            with open(CACHE_PATH) as f:
                data = json.load(f)
        except Exception:
            data = {}

        if data.get("date") != today_str or not data.get("items"):
            need_refill = True
        else:
            items = data["items"]
            item = items.pop(0)
            used = data.get("used", [])
            used.append(item["text"])
            data["items"] = items
            data["used"] = used[-40:]
            _atomic_write_json(CACHE_PATH, data)
            picked = (item.get("pose", fallback_pose), item["text"])
            if len(items) <= 2:
                need_refill = True

    if need_refill:
        prefetch_daily_async()

    return picked
