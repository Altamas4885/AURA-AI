"""
commands.py
===========
Defines `CommandHandler`, which owns every *built-in* (non-AI) command
AURA AI can execute: opening applications/websites, system utilities,
fun responses, and information lookups.

Design:
    - Each command is a small, self-contained method returning a string
      (the spoken/displayed reply).
    - `handle(text) -> Optional[str]` matches recognized speech against a
      table of trigger phrases and dispatches to the right method.
    - Returns None when no built-in command matches, signalling to the
      caller (assistant.py) that the text should be forwarded to Gemini.
    - Every method is defensive: platform-specific or optional-dependency
      failures are caught and turned into a friendly spoken message
      instead of raising, so the assistant never crashes on a command.
"""

from __future__ import annotations

import os
import platform
import random
import subprocess
import webbrowser
from typing import Callable, Optional

import requests

import config
import utils


class CommandHandler:
    """Executes built-in AURA AI commands and returns spoken responses."""

    def __init__(self, on_exit: Optional[Callable[[], None]] = None) -> None:
        """
        Args:
            on_exit: Optional callback invoked when the user asks to exit
                the assistant (lets the GUI shut down cleanly).
        """
        self._on_exit = on_exit
        self._os_name = platform.system()  # "Windows", "Darwin", "Linux"

        # Ordered list of (trigger_keywords, handler). First match wins,
        # so more specific phrases should be listed before generic ones.
        self._routes: list[tuple[tuple[str, ...], Callable[[str], str]]] = [
            (("what time", "current time", "tell me the time"), self._cmd_time),
            (("what date", "today's date", "what day is it"), self._cmd_date),
            (("open calculator",), self._cmd_open_calculator),
            (("open notepad",), self._cmd_open_notepad),
            (("open paint",), self._cmd_open_paint),
            (("open command prompt", "open cmd", "open terminal"), self._cmd_open_cmd),
            (("open vs code", "open visual studio code", "open vscode"), self._cmd_open_vscode),
            (("open chrome",), self._cmd_open_chrome),
            (("open youtube",), self._cmd_open_youtube),
            (("open gmail",), self._cmd_open_gmail),
            (("open google",), self._cmd_open_google),
            (("search youtube for", "search youtube"), self._cmd_search_youtube),
            (("search google for", "search google", "search for", "google"), self._cmd_search_google),
            (("weather",), self._cmd_weather),
            (("wikipedia", "who is", "what is"), self._cmd_wikipedia),
            (("shutdown", "shut down"), self._cmd_shutdown),
            (("restart", "reboot"), self._cmd_restart),
            (("sleep",), self._cmd_sleep),
            (("lock",), self._cmd_lock),
            (("tell me a joke", "joke"), self._cmd_joke),
            (("flip a coin", "flip coin", "toss a coin"), self._cmd_flip_coin),
            (("roll a dice", "roll dice", "roll the dice"), self._cmd_roll_dice),
            (("news", "headlines"), self._cmd_news),
            (("motivate me", "motivational quote", "quote"), self._cmd_quote),
            (("system information", "system info"), self._cmd_system_info),
            (("battery",), self._cmd_battery),
            (("internet speed",), self._cmd_internet_speed),
            (("volume up",), self._cmd_volume_up),
            (("volume down",), self._cmd_volume_down),
            (("mute",), self._cmd_mute),
            (("take a screenshot", "screenshot"), self._cmd_screenshot),
            (("open folder",), self._cmd_open_folder),
            (("open file",), self._cmd_open_file),
            (("exit", "quit", "goodbye", "shut yourself down", "stop listening"), self._cmd_exit),
        ]

    # ----------------------------------------------------------------
    # DISPATCH
    # ----------------------------------------------------------------

    def handle(self, text: str) -> Optional[str]:
        """
        Try to match `text` against known built-in commands.

        Returns the spoken response string if a command matched, else None
        (meaning: forward this text to the Gemini AI model instead).
        """
        cleaned = utils.clean_command_text(text)
        if not cleaned:
            return None

        for keywords, handler in self._routes:
            if any(keyword in cleaned for keyword in keywords):
                try:
                    return handler(cleaned)
                except Exception as exc:  # pragma: no cover - defensive
                    return f"Sorry, I ran into a problem with that command: {exc}"
        return None

    # ----------------------------------------------------------------
    # TIME / DATE
    # ----------------------------------------------------------------

    def _cmd_time(self, _: str) -> str:
        return f"The current time is {utils.get_current_time()}."

    def _cmd_date(self, _: str) -> str:
        return f"Today is {utils.get_current_date()}."

    # ----------------------------------------------------------------
    # APPLICATION LAUNCHERS
    # ----------------------------------------------------------------

    def _run(self, windows_cmd: list, mac_cmd: list, linux_cmd: list, friendly: str) -> str:
        """Run the correct subprocess command for the current OS."""
        try:
            if self._os_name == "Windows":
                subprocess.Popen(windows_cmd, shell=True)
            elif self._os_name == "Darwin":
                subprocess.Popen(mac_cmd)
            else:
                subprocess.Popen(linux_cmd)
            return f"Opening {friendly} now."
        except Exception:
            return f"I couldn't open {friendly} on this system. It may not be installed."

    def _cmd_open_calculator(self, _: str) -> str:
        return self._run(["calc"], ["open", "-a", "Calculator"], ["gnome-calculator"], "Calculator")

    def _cmd_open_notepad(self, _: str) -> str:
        return self._run(["notepad"], ["open", "-a", "TextEdit"], ["gedit"], "Notepad")

    def _cmd_open_paint(self, _: str) -> str:
        return self._run(["mspaint"], ["open", "-a", "Preview"], ["kolourpaint"], "Paint")

    def _cmd_open_cmd(self, _: str) -> str:
        return self._run(
            ["cmd"], ["open", "-a", "Terminal"], ["x-terminal-emulator"], "the command prompt"
        )

    def _cmd_open_vscode(self, _: str) -> str:
        return self._run(["code"], ["open", "-a", "Visual Studio Code"], ["code"], "VS Code")

    # ----------------------------------------------------------------
    # WEB SHORTCUTS
    # ----------------------------------------------------------------

    def _cmd_open_chrome(self, _: str) -> str:
        webbrowser.open("https://www.google.com")
        return "Opening Chrome now."

    def _cmd_open_youtube(self, _: str) -> str:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube now."

    def _cmd_open_gmail(self, _: str) -> str:
        webbrowser.open("https://mail.google.com")
        return "Opening Gmail now."

    def _cmd_open_google(self, _: str) -> str:
        webbrowser.open("https://www.google.com")
        return "Opening Google now."

    def _cmd_search_google(self, text: str) -> str:
        query = self._extract_query(text, ("search google for", "search google", "search for", "google"))
        if not query:
            return "What would you like me to search for on Google?"
        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
        return f"Searching Google for {query}."

    def _cmd_search_youtube(self, text: str) -> str:
        query = self._extract_query(text, ("search youtube for", "search youtube"))
        if not query:
            return "What would you like me to search for on YouTube?"
        webbrowser.open(f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}")
        return f"Searching YouTube for {query}."

    @staticmethod
    def _extract_query(text: str, keywords: tuple) -> str:
        """Pull the search term out of a phrase like 'search google for cats'."""
        for kw in sorted(keywords, key=len, reverse=True):
            if kw in text:
                return text.split(kw, 1)[1].strip()
        return ""

    # ----------------------------------------------------------------
    # WEATHER / WIKIPEDIA / NEWS
    # ----------------------------------------------------------------

    def _cmd_weather(self, text: str) -> str:
        if not config.WEATHER_API_KEY:
            return (
                "Weather lookup needs an OpenWeatherMap API key. "
                "Add WEATHER_API_KEY to your environment to enable this."
            )
        city = self._extract_query(text, ("weather in", "weather for", "weather")) or "your area"
        try:
            resp = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": config.WEATHER_API_KEY, "units": "metric"},
                timeout=5,
            )
            data = resp.json()
            if resp.status_code != 200:
                return f"I couldn't find weather data for {city}."
            desc = data["weather"][0]["description"]
            temp = data["main"]["temp"]
            return f"It's currently {temp}°C with {desc} in {city.title()}."
        except requests.RequestException:
            return "I couldn't reach the weather service. Please check your internet connection."

    def _cmd_wikipedia(self, text: str) -> str:
        query = self._extract_query(text, ("wikipedia", "who is", "what is")) or text
        try:
            import wikipedia

            wikipedia.set_lang("en")
            summary = wikipedia.summary(query, sentences=2, auto_suggest=True)
            return summary
        except ImportError:
            return "Install the 'wikipedia' package to enable Wikipedia lookups."
        except Exception:
            return f"I couldn't find a clear Wikipedia result for '{query}'."

    def _cmd_news(self, _: str) -> str:
        if not config.NEWS_API_KEY:
            return (
                "News headlines need a NewsAPI key. "
                "Add NEWS_API_KEY to your environment to enable this."
            )
        try:
            resp = requests.get(
                "https://newsapi.org/v2/top-headlines",
                params={"country": "us", "apiKey": config.NEWS_API_KEY, "pageSize": 5},
                timeout=5,
            )
            articles = resp.json().get("articles", [])
            if not articles:
                return "I couldn't find any news headlines right now."
            headlines = "\n".join(f"- {a['title']}" for a in articles[:5])
            return f"Here are the top headlines:\n{headlines}"
        except requests.RequestException:
            return "I couldn't reach the news service. Please check your internet connection."

    # ----------------------------------------------------------------
    # POWER / SYSTEM CONTROL
    # ----------------------------------------------------------------

    def _cmd_shutdown(self, _: str) -> str:
        try:
            if self._os_name == "Windows":
                subprocess.Popen(["shutdown", "/s", "/t", "5"])
            elif self._os_name == "Darwin":
                subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
            else:
                subprocess.Popen(["shutdown", "-h", "now"])
            return "Shutting down the system in five seconds."
        except Exception:
            return "I don't have permission to shut down this system."

    def _cmd_restart(self, _: str) -> str:
        try:
            if self._os_name == "Windows":
                subprocess.Popen(["shutdown", "/r", "/t", "5"])
            elif self._os_name == "Darwin":
                subprocess.Popen(["osascript", "-e", 'tell app "System Events" to restart'])
            else:
                subprocess.Popen(["shutdown", "-r", "now"])
            return "Restarting the system in five seconds."
        except Exception:
            return "I don't have permission to restart this system."

    def _cmd_sleep(self, _: str) -> str:
        try:
            if self._os_name == "Windows":
                subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
            elif self._os_name == "Darwin":
                subprocess.Popen(["pmset", "sleepnow"])
            else:
                subprocess.Popen(["systemctl", "suspend"])
            return "Putting the system to sleep."
        except Exception:
            return "I couldn't put this system to sleep."

    def _cmd_lock(self, _: str) -> str:
        try:
            if self._os_name == "Windows":
                subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
            elif self._os_name == "Darwin":
                subprocess.Popen(
                    ["/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession", "-suspend"]
                )
            else:
                subprocess.Popen(["xdg-screensaver", "lock"])
            return "Locking the PC now."
        except Exception:
            return "I couldn't lock this system."

    # ----------------------------------------------------------------
    # FUN
    # ----------------------------------------------------------------

    _JOKES = [
        "Why do programmers prefer dark mode? Because light attracts bugs.",
        "I told my computer I needed a break, and it said 'no problem, I'll go to sleep.'",
        "Why did the developer go broke? Because they used up all their cache.",
        "There are 10 types of people in the world: those who understand binary, and those who don't.",
        "Why do Java developers wear glasses? Because they don't see sharp.",
    ]

    _QUOTES = [
        "Success is not final, failure is not fatal: it is the courage to continue that counts.",
        "The only way to do great work is to love what you do.",
        "Believe you can and you're halfway there.",
        "Your limitation—it's only your imagination.",
        "Great things never come from comfort zones.",
    ]

    def _cmd_joke(self, _: str) -> str:
        return random.choice(self._JOKES)

    def _cmd_flip_coin(self, _: str) -> str:
        return f"The coin landed on {random.choice(['Heads', 'Tails'])}."

    def _cmd_roll_dice(self, _: str) -> str:
        return f"You rolled a {random.randint(1, 6)}."

    def _cmd_quote(self, _: str) -> str:
        return random.choice(self._QUOTES)

    # ----------------------------------------------------------------
    # SYSTEM INFO
    # ----------------------------------------------------------------

    def _cmd_system_info(self, _: str) -> str:
        return utils.get_system_info()

    def _cmd_battery(self, _: str) -> str:
        return utils.get_battery_percentage()

    def _cmd_internet_speed(self, _: str) -> str:
        return utils.get_internet_speed()

    # ----------------------------------------------------------------
    # VOLUME CONTROL
    # ----------------------------------------------------------------

    def _cmd_volume_up(self, _: str) -> str:
        return self._adjust_volume(up=True)

    def _cmd_volume_down(self, _: str) -> str:
        return self._adjust_volume(up=False)

    def _adjust_volume(self, up: bool) -> str:
        try:
            if self._os_name == "Windows":
                key = "0xAF" if up else "0xAE"  # volume up / down virtual key codes
                for _ in range(2):
                    subprocess.Popen(
                        ["powershell", "-c", f"(New-Object -ComObject WScript.Shell).SendKeys([char]{key})"]
                    )
            elif self._os_name == "Darwin":
                delta = "+10" if up else "-10"
                subprocess.Popen(
                    ["osascript", "-e", f"set volume output volume (output volume of (get volume settings) {delta})"]
                )
            else:
                delta = "10%+" if up else "10%-"
                subprocess.Popen(["amixer", "-D", "pulse", "sset", "Master", delta])
            return f"Volume {'increased' if up else 'decreased'}."
        except Exception:
            return "I couldn't adjust the system volume on this device."

    def _cmd_mute(self, _: str) -> str:
        try:
            if self._os_name == "Windows":
                subprocess.Popen(
                    ["powershell", "-c", "(New-Object -ComObject WScript.Shell).SendKeys([char]0xAD)"]
                )
            elif self._os_name == "Darwin":
                subprocess.Popen(["osascript", "-e", "set volume output muted true"])
            else:
                subprocess.Popen(["amixer", "-D", "pulse", "sset", "Master", "mute"])
            return "Muted."
        except Exception:
            return "I couldn't mute this device."

    # ----------------------------------------------------------------
    # FILES / SCREENSHOT
    # ----------------------------------------------------------------

    def _cmd_screenshot(self, _: str) -> str:
        try:
            path = utils.take_screenshot()
            return f"Screenshot saved to {path}."
        except Exception as exc:
            return f"I couldn't take a screenshot: {exc}"

    def _cmd_open_folder(self, text: str) -> str:
        folder = self._extract_query(text, ("open folder",)) or os.path.expanduser("~")
        folder = os.path.expanduser(folder.strip()) or os.path.expanduser("~")
        if not os.path.isdir(folder):
            return f"I couldn't find a folder named '{folder}'."
        try:
            if self._os_name == "Windows":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif self._os_name == "Darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
            return f"Opening folder {folder}."
        except Exception:
            return f"I couldn't open the folder {folder}."

    def _cmd_open_file(self, text: str) -> str:
        file_path = self._extract_query(text, ("open file",))
        file_path = os.path.expanduser(file_path.strip())
        if not file_path or not os.path.isfile(file_path):
            return "Please specify a valid, existing file path to open."
        try:
            if self._os_name == "Windows":
                os.startfile(file_path)  # type: ignore[attr-defined]
            elif self._os_name == "Darwin":
                subprocess.Popen(["open", file_path])
            else:
                subprocess.Popen(["xdg-open", file_path])
            return f"Opening file {file_path}."
        except Exception:
            return f"I couldn't open the file {file_path}."

    # ----------------------------------------------------------------
    # EXIT
    # ----------------------------------------------------------------

    def _cmd_exit(self, _: str) -> str:
        if self._on_exit:
            self._on_exit()
        return "Goodbye! Shutting down AURA AI."
