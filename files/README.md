# AURA AI — Intelligent Voice Assistant

A modern, desktop AI voice assistant built with **Python**, **CustomTkinter**, and the **Google Gemini API** — featuring a futuristic dark/neon glassmorphism-inspired interface, wake-word activation, natural conversation memory, and 30+ built-in commands.

![Python](https://img.shields.io/badge/Python-3.12+-blue) ![License](https://img.shields.io/badge/License-MIT-green) ![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## 📖 Project Description

AURA AI is a final-year-project-grade voice assistant that combines classic rule-based commands (open apps, check the weather, system info, etc.) with generative AI conversation powered by Google Gemini. It listens continuously for the wake word **"Hey Aura"**, transcribes speech in the background without freezing the UI, and responds both visually (animated chat bubbles) and audibly (natural text-to-speech).

The interface is split into three panels:

- **Left Panel** — Assistant identity, live status, clock, date, and settings/exit controls.
- **Center Panel** — A large animated microphone that pulses differently depending on state (Idle / Listening / Thinking / Speaking), plus manual controls and a typed-command fallback.
- **Right Panel** — A scrollable conversation history with distinct color-coded bubbles for the user and AURA.

---

## ✨ Features

- 🎙️ **Wake-word activation** — "Hey Aura" triggers hands-free listening.
- 🧠 **Gemini AI integration** — natural, context-aware conversation with session memory.
- ⚡ **30+ built-in commands** — apps, web search, system utilities, fun responses, and more (full list below).
- 🖥️ **Modern GUI** — dark mode, blue/purple neon accents, glassmorphism panels, rounded buttons, responsive 1200×750 layout.
- 🎨 **Animated microphone** — canvas-drawn pulsing rings, no external animation assets required.
- 💬 **Conversation history** — scrollable, color-coded chat bubbles with timestamps.
- ⌨️ **Typed-command fallback** — everything voice can do, text can do too.
- 🌗 **Theme switching** — Dark/Light appearance toggle in Settings.
- 🗣️ **Voice customization** — voice selection and speech-speed slider.
- 🩺 **Diagnostics** — one-click microphone test and Gemini API connectivity test.
- 🌐 **Bilingual** — English by default, with Hindi speech recognition/response support.
- 🛡️ **Robust error handling** — no internet, missing microphone, API errors, and unclear speech are all handled gracefully without crashing.
- 🧵 **Multithreaded** — voice recognition and AI calls run in background threads; the GUI never freezes.

---

## 🗂️ Folder Structure

```
AURA_AI/
│
├── main.py            # Application entry point
├── gui.py              # CustomTkinter interface (panels, animation, settings)
├── assistant.py         # Core assistant: speech recognition, TTS, Gemini, wake word
├── commands.py          # Built-in command handler (30+ commands)
├── config.py             # API keys, colors, fonts, tunable settings
├── utils.py              # Time/date, system info, battery, screenshot helpers
├── requirements.txt      # Python dependencies
├── README.md              # This file
├── assets/
│   ├── logo.png
│   ├── mic.png
│   └── background.png
└── screenshots/           # Add your own app screenshots here
```

---

## 🧰 Requirements

- Python 3.12+ (3.9+ generally works, but 3.12 is recommended)
- A working microphone and speakers
- A free [Google Gemini API key](https://ai.google.dev/)
- (Optional) [OpenWeatherMap](https://openweathermap.org/api) key for the weather command
- (Optional) [NewsAPI](https://newsapi.org/) key for news headlines

---

## ⚙️ Installation

1. **Clone or download this project**, then open the folder in VS Code / your terminal.

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   > **PyAudio install notes:**
   > - Windows: usually installs cleanly via pip. If it fails, grab a matching wheel from Christoph Gohlke's [Unofficial Windows Binaries](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio).
   > - macOS: `brew install portaudio` before `pip install pyaudio`.
   > - Linux: `sudo apt-get install python3-pyaudio portaudio19-dev`.

4. **Set your Gemini API key** as an environment variable (recommended):
   ```bash
   # Windows (PowerShell)
   setx GEMINI_API_KEY "your-key-here"

   # macOS / Linux
   export GEMINI_API_KEY="your-key-here"
   ```
   Alternatively, edit the placeholder directly in `config.py`.

   Optional extras:
   ```bash
   export WEATHER_API_KEY="your-openweathermap-key"
   export NEWS_API_KEY="your-newsapi-key"
   ```

---

## ▶️ Run Instructions

```bash
python main.py
```

Click **Start Listening**, then say **"Hey Aura"** followed by your command — e.g. *"Hey Aura, what's the time?"* — or simply type a command into the text box at the bottom of the center panel.

---

## 🗣️ Built-in Commands

| Category | Examples |
|---|---|
| Time & Date | "what time is it", "today's date" |
| Apps | "open calculator", "open notepad", "open paint", "open command prompt", "open VS Code" |
| Web | "open chrome", "open YouTube", "open Gmail", "open Google", "search Google for cats", "search YouTube for lofi" |
| Info | "weather in London", "wikipedia Albert Einstein", "news headlines", "system information", "battery percentage", "internet speed" |
| System | "shutdown", "restart", "sleep", "lock", "volume up/down", "mute", "take a screenshot" |
| Files | "open folder Downloads", "open file C:\path\to\file.txt" |
| Fun | "tell me a joke", "flip a coin", "roll a dice", "motivational quote" |
| Session | "exit", "quit", "goodbye" |

Anything that doesn't match a built-in command is automatically forwarded to Gemini AI for a natural, conversational reply.

---

## 📸 Screenshots

Add screenshots of the running app to the `screenshots/` folder and reference them here, e.g.:

```markdown
![Main Interface](screenshots/main_interface.png)
![Settings Window](screenshots/settings.png)
```

---

## 🚀 Future Improvements

- Persistent conversation history across sessions (SQLite/JSON store)
- Custom wake-word engine (e.g. Porcupine) for offline, lower-latency detection
- Plugin system for third-party command extensions
- Multi-user voice profile recognition
- Smart-home integration (lights, thermostats, IoT)
- Packaging as a standalone `.exe` / `.app` installer

---

## 📄 License

This project is released under the **MIT License** — free to use, modify, and distribute with attribution.

---

## 👤 Author

Built as an AI-powered final-year engineering project demonstrating applied Python, GUI design, multithreading, and generative AI integration.
