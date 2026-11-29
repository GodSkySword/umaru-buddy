# Umaru Buddy 🧡

A small, draggable Umaru-chan-inspired desktop companion for Kubuntu and KDE Plasma. It stays above normal windows, can sit along the bottom edge, shows speech clouds, opens a web search, and can send prompts to Gemini or Groq. The included app is a starter implementation; character artwork is intentionally not bundled.

## Overview & Readings / Notes

### What it does

- A frameless always-on-top buddy window, initially positioned near the lower-right corner of the current screen's usable area.
- Drag the buddy with the left mouse button to reposition it. A small idle wiggle starts after a quiet period.
- Speech clouds show welcome text, hydration/snack reminders, low-battery notices, AI answers, and readable API errors.
- `Ctrl+Alt+S` opens a Google search box; `Ctrl+Alt+G` asks the configured AI provider. These Qt shortcuts work while the buddy window is active/focused. For a global KDE shortcut, bind a KDE custom shortcut to launch the app; the current shortcuts are window-scoped.
- Battery checks read Kubuntu's `/sys/class/power_supply/BAT*/` data when available. If no battery is found, the feature quietly stays inactive.

### Pose naming and artwork

Put transparent PNG poses in `Images/` with zero-padded numeric filenames: `001.png`, `002.png`, `003.png`, and so on. The starter currently displays `Images/001.png`; additional numbered poses are ready for future animation/state mapping. Keep this project's own or properly licensed artwork there. No copyrighted character images are included.

### Configuration readings / parameters

Edit `umaru_buddy/config.py` to tune defaults:

| Setting | Default | Meaning |
| --- | ---: | --- |
| `BUDDY_WIDTH`, `BUDDY_HEIGHT` | `190 x 230` | Window / displayed pose dimensions in pixels |
| `RIGHT_MARGIN`, `BOTTOM_MARGIN` | `24`, `8` | Initial offset from the screen's usable right and bottom edges |
| `JITTER_INTERVAL_MS`, `JITTER_PIXELS` | `9000`, `2` | Idle movement sampling interval and maximum pixel offset |
| `IDLE_AFTER_SECONDS` | `180` | Quiet time before idle wiggle starts |
| `HYDRATION_INTERVAL_MINUTES` | `60` | Water reminder interval; set to `0` to disable |
| `SNACK_INTERVAL_MINUTES` | `180` | Snack/stretch reminder interval; set to `0` to disable |
| `LOW_BATTERY_PERCENT` | `20` | One reminder when discharging below this level |
| `REMINDER_CHECK_INTERVAL_MS` | `60000` | Reminder and battery polling cadence |

AI provider selection uses `UMARU_AI_PROVIDER=gemini` or `groq`. Optional model overrides are `GEMINI_MODEL` and `GROQ_MODEL`. The default persona prompt is in `PERSONA_PROMPT`: friendly, concise Hinglish/English, useful answers, and no claims of computer control or access to private information. Adjust that prompt locally if desired, but don't put API keys in source or commit them.

## Setup & Usage

### Run on Kubuntu

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
cd ~/path/to/umaru-buddy
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/run.sh
```

The buddy runs without artwork and shows a reminder to add `Images/001.png`. For the shortcut test, click/focus the buddy, press `Ctrl+Alt+S`, search for a phrase, then focus it again and press `Ctrl+Alt+G` to enter an AI prompt. Drag with the left mouse button to check placement/dragging.

### Gemini / Groq API keys (safe local environment)

Create a user-only environment file outside the repository. It is not tracked by Git:

```bash
mkdir -p ~/.config/umaru-buddy
nano ~/.config/umaru-buddy/env
chmod 600 ~/.config/umaru-buddy/env
```

Add **one** provider and its key to that local file (replace the placeholder on your machine; never paste a real key into README, source, issue, or commit):

```bash
export UMARU_AI_PROVIDER=gemini
export GEMINI_API_KEY='YOUR_GEMINI_KEY_HERE'
# Optional: export GEMINI_MODEL='gemini-2.0-flash'
```

Or use Groq instead:

```bash
export UMARU_AI_PROVIDER=groq
export GROQ_API_KEY='YOUR_GROQ_KEY_HERE'
# Optional: export GROQ_MODEL='llama-3.3-70b-versatile'
```

`scripts/run.sh` loads this file when present. Keep the quotes around the value if it contains shell-special characters, and keep file permissions at `600`. The app reads credentials from environment variables only; it does not store or log them. `.env` is ignored, but this project does not automatically load `.env` files.

### Autostart and taskbar pinning

With dependencies installed in `.venv`, run:

```bash
bash scripts/install_autostart.sh
```

This creates a launcher in `~/.local/share/applications/` and a KDE autostart entry in `~/.config/autostart/`. Log out/in (or run the launcher) to confirm. To pin it, open the KDE application launcher, search **Umaru Buddy**, right-click the entry, and choose **Pin to Task Manager** (wording may vary by Plasma version). Remove `~/.config/autostart/umaru-buddy.desktop` to disable autostart.

### Push local changes to GitHub

From the cloned repository after making your changes, run:

```bash
git add .
git commit -m "Update Umaru buddy"
git push https://github.com/GodSkySword/umaru-buddy.git main
```

If you have not cloned it yet: `git clone https://github.com/GodSkySword/umaru-buddy.git` and `cd umaru-buddy` first.

## Troubleshooting

- **Missing pose / blank artwork:** confirm the exact case-sensitive path `Images/001.png`; use a readable PNG. The text fallback means the app can still start without art.
- **App won't start / missing PySide6:** activate `.venv`, rerun `python -m pip install -r requirements.txt`, then use `bash scripts/run.sh`. Check `python --version` and `python -c 'import PySide6'`.
- **Autostart or permissions:** run the installer with `bash scripts/install_autostart.sh`; check that `~/.config/autostart/umaru-buddy.desktop` exists and the path in the entry still points to this checkout. `bash scripts/run.sh` does not require executable permission.
- **AI error:** verify `UMARU_AI_PROVIDER` is exactly `gemini` or `groq`, that the matching key variable is present in `~/.config/umaru-buddy/env`, and that the key/model has access and network connectivity. HTTP status and connection errors appear in a speech cloud. No key is required for the buddy, drag, reminders, or web search.
- **Shortcut does nothing:** click the buddy first; shortcuts are window-scoped, not global. Confirm another KDE shortcut is not using the same key combination.
