"""
utils.py
========
General-purpose helper functions used across the AURA AI project:
date/time formatting, greetings, system information, battery status,
internet speed testing, and screenshot capture.

Kept dependency-light and defensive: every function fails soft (returns a
friendly string) instead of raising, so the GUI never crashes because of a
missing sensor (e.g. a desktop PC without a battery).
"""

from __future__ import annotations

import datetime
import os
import platform
import socket
import time
from typing import Optional


# --------------------------------------------------------------------------
# DATE / TIME
# --------------------------------------------------------------------------

def get_current_time() -> str:
    """Return the current time formatted like '03:45 PM'."""
    return datetime.datetime.now().strftime("%I:%M %p")


def get_current_date() -> str:
    """Return today's date formatted like 'Thursday, 09 July 2026'."""
    return datetime.datetime.now().strftime("%A, %d %B %Y")


def get_greeting() -> str:
    """Return a time-appropriate greeting ('Good morning', etc.)."""
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        return "Good morning"
    if 12 <= hour < 17:
        return "Good afternoon"
    if 17 <= hour < 21:
        return "Good evening"
    return "Good night"


# --------------------------------------------------------------------------
# SYSTEM INFORMATION
# --------------------------------------------------------------------------

def get_system_info() -> str:
    """Return a short, human-readable system information summary."""
    try:
        uname = platform.uname()
        cpu_cores = os.cpu_count() or "unknown"
        return (
            f"System: {uname.system} {uname.release}\n"
            f"Machine: {uname.machine}\n"
            f"Processor: {uname.processor or 'N/A'}\n"
            f"CPU Cores: {cpu_cores}\n"
            f"Python: {platform.python_version()}"
        )
    except Exception as exc:  # pragma: no cover - defensive
        return f"Could not retrieve system information ({exc})."


def get_battery_percentage() -> str:
    """Return battery percentage & charging status, or a graceful message."""
    try:
        import psutil  # imported lazily; optional dependency

        battery = psutil.sensors_battery()
        if battery is None:
            return "This device does not report battery information."
        status = "charging" if battery.power_plugged else "on battery"
        return f"Battery is at {battery.percent}% and currently {status}."
    except ImportError:
        return "Install 'psutil' to enable battery reporting."
    except Exception as exc:  # pragma: no cover - defensive
        return f"Could not read battery status ({exc})."


def check_internet_connection(host: str = "8.8.8.8", port: int = 53, timeout: int = 3) -> bool:
    """Quick, low-cost check for internet connectivity (DNS ping to Google)."""
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except OSError:
        return False


def get_internet_speed() -> str:
    """
    Return an approximate download speed estimate.

    Uses the optional 'speedtest-cli' package if available; otherwise
    reports connectivity only, to avoid a heavy/slow dependency by default.
    """
    try:
        import speedtest  # optional dependency

        st = speedtest.Speedtest()
        st.get_best_server()
        download_mbps = st.download() / 1_000_000
        return f"Your current download speed is approximately {download_mbps:.2f} Mbps."
    except ImportError:
        if check_internet_connection():
            return "You are connected to the internet. Install 'speedtest-cli' for exact speed."
        return "No internet connection detected."
    except Exception as exc:  # pragma: no cover - defensive
        return f"Could not measure internet speed ({exc})."


# --------------------------------------------------------------------------
# SCREENSHOT
# --------------------------------------------------------------------------

def take_screenshot(save_dir: Optional[str] = None) -> str:
    """Capture the screen and save it as a timestamped PNG. Returns the path."""
    try:
        import pyautogui  # imported lazily; requires a display

        save_dir = save_dir or os.path.join(os.path.expanduser("~"), "Pictures")
        os.makedirs(save_dir, exist_ok=True)
        filename = f"aura_screenshot_{int(time.time())}.png"
        path = os.path.join(save_dir, filename)
        image = pyautogui.screenshot()
        image.save(path)
        return path
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(f"Screenshot failed: {exc}") from exc


# --------------------------------------------------------------------------
# TEXT HELPERS
# --------------------------------------------------------------------------

def clean_command_text(text: str) -> str:
    """Lower-case and strip a recognized voice string for command matching."""
    return text.strip().lower()


def truncate(text: str, max_len: int = 120) -> str:
    """Truncate long text for compact GUI/log display."""
    return text if len(text) <= max_len else text[: max_len - 1] + "…"
