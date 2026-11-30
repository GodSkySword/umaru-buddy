# Umaru Buddy — AI Anime Desktop Companion for Linux

A lightweight, zero-dependency Umaru Doma (*Himouto! Umaru-chan*) desktop companion built with PyQt6 for KDE Plasma / Kubuntu.

## Features
- 13 Context-Aware Poses: Reacts to battery level, CPU/RAM load, internet status, late-night gaming, meal breaks, and holidays.
- Dual-AI Failover & Live Search: Uses Google Gemini Flash-Lite (with live Google Search grounding) as primary and Groq (`Llama 3.1 / 3.3`) as automatic backup, plus a zero-wait daily banter cache.
- Adaptive Manga Cloud: Comic speech tail with auto Day (Manga Paper) & Night (Obsidian Dark `#121214` + `#CE2029`) themes.
- Productivity & Quick Shortcuts:
  - `Alt + U` — Global hotkey to summon chat from any window
  - `cb` — Explain or fix whatever is currently in your clipboard
  - `focus: 25` — 25-minute distraction-free sprint timer with victory celebration
  - `? <query>` / `yt: <video>` / `ddg: <query>` — Instant browser search

## Quick Setup
1. Clone the repository:
   ```bash
   git clone https://github.com/GodSkySword/umaru-buddy.git
   cd umaru-buddy
   ```
2. Add your free API keys:
   ```bash
   cp secrets.example.json secrets.json
   # Paste your Gemini AI Studio and/or Groq API keys inside secrets.json
   ```
3. Run the companion:
   ```bash
   python3 umaru_buddy.py
   ```
