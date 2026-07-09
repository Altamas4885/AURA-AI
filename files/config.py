"""
config.py
=========
Central configuration module for AURA AI.

Store all secrets, constants, and tunable settings here so the rest of the
codebase never hard-codes values. API keys are read from environment
variables first (recommended for security) and fall back to a placeholder
string for local/offline development convenience.

SECURITY NOTE:
    Never commit a real API key to source control. Prefer setting the
    GEMINI_API_KEY environment variable:

        # Windows (PowerShell)
        setx GEMINI_API_KEY "your-key-here"

        # macOS / Linux
        export GEMINI_API_KEY="your-key-here"
"""

import os
from dataclasses import dataclass
from typing import Tuple

# --------------------------------------------------------------------------
# API CONFIGURATION
# --------------------------------------------------------------------------

# Gemini API key: environment variable takes priority over the placeholder.
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")

# The Gemini model used for conversational responses.
# "gemini-1.5-flash" is fast and cost-efficient; swap for "gemini-1.5-pro"
# for higher quality answers if your quota allows it.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

# Optional: OpenWeatherMap API key for the weather command.
# Get a free key at https://openweathermap.org/api
WEATHER_API_KEY: str = os.getenv("WEATHER_API_KEY", "")

# Optional: NewsAPI key for the news-headlines command.
# Get a free key at https://newsapi.org
NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "")


# --------------------------------------------------------------------------
# ASSISTANT IDENTITY
# --------------------------------------------------------------------------

ASSISTANT_NAME: str = "AURA AI"
WAKE_WORD: str = "hey aura"
DEFAULT_LANGUAGE: str = "en"          # "en" or "hi"
SUPPORTED_LANGUAGES: Tuple[str, ...] = ("en", "hi")

SYSTEM_PERSONA_PROMPT: str = (
    "You are AURA AI, a professional, friendly, confident and intelligent "
    "voice assistant. You speak naturally and conversationally, never "
    "robotically. Keep spoken replies concise (2-4 sentences) unless the "
    "user explicitly asks for detail, because your answers are read aloud "
    "by a text-to-speech engine. If the user writes in Hindi, reply in "
    "Hindi. Always be warm, helpful, and to the point."
)


# --------------------------------------------------------------------------
# GUI CONFIGURATION
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class GuiConfig:
    """Static GUI configuration values."""

    window_title: str = f"{ASSISTANT_NAME} - Intelligent Voice Assistant"
    window_width: int = 1200
    window_height: int = 750
    min_width: int = 1000
    min_height: int = 650

    # Appearance
    default_appearance: str = "dark"          # "dark" or "light"
    default_color_theme: str = "blue"

    # Neon color palette (hex) used across custom widgets
    color_bg_primary: str = "#0b0f1a"
    color_bg_secondary: str = "#121826"
    color_bg_panel: str = "#161d2e"
    color_bg_panel_light: str = "#1c2438"
    color_neon_blue: str = "#3ea6ff"
    color_neon_purple: str = "#a259ff"
    color_neon_purple_dark: str = "#7b2ff7"
    color_text_primary: str = "#eaf0ff"
    color_text_secondary: str = "#8892a6"
    color_user_bubble: str = "#1f2a44"
    color_ai_bubble: str = "#2a1f44"
    color_success: str = "#39d98a"
    color_danger: str = "#ff5470"
    color_warning: str = "#ffb020"
    color_idle: str = "#5b6478"

    font_family: str = "Segoe UI"
    font_family_heading: str = "Segoe UI Semibold"


GUI_CONFIG = GuiConfig()


# --------------------------------------------------------------------------
# VOICE / SPEECH CONFIGURATION
# --------------------------------------------------------------------------

@dataclass
class VoiceConfig:
    """Tunable speech recognition & synthesis settings."""

    energy_threshold: int = 300          # Microphone sensitivity
    pause_threshold: float = 0.8         # Seconds of silence => end of phrase
    dynamic_energy_threshold: bool = True
    listen_timeout: int = 6              # Seconds to wait for phrase to start
    phrase_time_limit: int = 12          # Max seconds for a single phrase
    max_retries: int = 3                 # Retries on unclear speech

    tts_rate: int = 180                  # Words per minute
    tts_volume: float = 1.0              # 0.0 - 1.0
    prefer_female_voice: bool = True


VOICE_CONFIG = VoiceConfig()


# --------------------------------------------------------------------------
# PATHS
# --------------------------------------------------------------------------

BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR: str = os.path.join(BASE_DIR, "assets")
SCREENSHOTS_DIR: str = os.path.join(BASE_DIR, "screenshots")

LOGO_PATH: str = os.path.join(ASSETS_DIR, "logo.png")
MIC_PATH: str = os.path.join(ASSETS_DIR, "mic.png")
BACKGROUND_PATH: str = os.path.join(ASSETS_DIR, "background.png")


# --------------------------------------------------------------------------
# MISC
# --------------------------------------------------------------------------

MAX_CHAT_HISTORY: int = 200           # Max messages kept in memory/GUI
CONVERSATION_CONTEXT_TURNS: int = 10  # Turns of context sent to Gemini
