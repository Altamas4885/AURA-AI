"""
assistant.py
============
Core "brain" of AURA AI: wraps speech recognition, text-to-speech, the
Gemini API, and the built-in command handler behind one clean class,
`AuraAssistant`.

The assistant runs its wake-word / listening loop on a background thread
so the GUI (Tkinter's main thread) is never blocked. All communication
back to the GUI happens through callback functions supplied by the caller,
never by touching Tkinter widgets directly from a worker thread.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, List, Optional

import config
from commands import CommandHandler

# --------------------------------------------------------------------------
# Optional imports guarded so the module can still be imported (and the GUI
# opened) even if a dependency like PyAudio is missing on this machine --
# the assistant will simply report the error instead of crashing on import.
# --------------------------------------------------------------------------
try:
    import speech_recognition as sr
except ImportError:  # pragma: no cover
    sr = None

try:
    import pyttsx3
except ImportError:  # pragma: no cover
    pyttsx3 = None

try:
    import google.generativeai as genai
except ImportError:  # pragma: no cover
    genai = None


StatusCallback = Callable[[str], None]          # e.g. "Listening...", "Thinking..."
MessageCallback = Callable[[str, str], None]    # (sender: "user"|"ai", text)
ErrorCallback = Callable[[str], None]


class AuraAssistant:
    """
    Orchestrates speech recognition, wake-word detection, command handling,
    Gemini AI conversation, and text-to-speech for AURA AI.
    """

    def __init__(
        self,
        on_status_change: StatusCallback,
        on_message: MessageCallback,
        on_error: Optional[ErrorCallback] = None,
    ) -> None:
        """
        Args:
            on_status_change: called with one of
                "Idle", "Listening...", "Thinking...", "Speaking..."
            on_message: called with (sender, text) whenever the user or the
                AI produces a new chat message, so the GUI can render it.
            on_error: called with a friendly error string on recoverable
                failures (no internet, mic missing, API errors, etc).
        """
        self._on_status_change = on_status_change
        self._on_message = on_message
        self._on_error = on_error or (lambda msg: None)

        self._running = False
        self._listen_thread: Optional[threading.Thread] = None
        self._wake_word_active = True  # if False, process every phrase (no wake word gate)

        self._conversation: List[dict] = []  # [{"role": "user"/"model", "text": str}, ...]
        self._language = config.DEFAULT_LANGUAGE

        self._command_handler = CommandHandler(on_exit=self.stop)

        self._init_speech_recognition()
        self._init_text_to_speech()
        self._init_gemini()

    # ----------------------------------------------------------------
    # INITIALIZATION
    # ----------------------------------------------------------------

    def _init_speech_recognition(self) -> None:
        self.recognizer = None
        self.microphone = None
        if sr is None:
            self._on_error("SpeechRecognition / PyAudio is not installed. Voice input is disabled.")
            return
        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = config.VOICE_CONFIG.energy_threshold
            self.recognizer.pause_threshold = config.VOICE_CONFIG.pause_threshold
            self.recognizer.dynamic_energy_threshold = config.VOICE_CONFIG.dynamic_energy_threshold
            self.microphone = sr.Microphone()
        except OSError as exc:
            self._on_error(f"No microphone detected: {exc}")
        except Exception as exc:  # pragma: no cover - defensive
            self._on_error(f"Could not initialize speech recognition: {exc}")

    def _init_text_to_speech(self) -> None:
        self.tts_engine = None
        if pyttsx3 is None:
            self._on_error("pyttsx3 is not installed. Voice output is disabled.")
            return
        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty("rate", config.VOICE_CONFIG.tts_rate)
            self.tts_engine.setProperty("volume", config.VOICE_CONFIG.tts_volume)
            if config.VOICE_CONFIG.prefer_female_voice:
                self._select_preferred_voice()
        except Exception as exc:  # pragma: no cover - defensive
            self._on_error(f"Could not initialize text-to-speech: {exc}")

    def _select_preferred_voice(self) -> None:
        """Pick a female-sounding voice if one is available on this OS."""
        if not self.tts_engine:
            return
        try:
            voices = self.tts_engine.getProperty("voices")
            for voice in voices:
                name = (voice.name or "").lower()
                if any(kw in name for kw in ("zira", "female", "eva", "susan", "samantha")):
                    self.tts_engine.setProperty("voice", voice.id)
                    return
        except Exception:
            pass  # fall back silently to the default voice

    def _init_gemini(self) -> None:
        self.gemini_model = None
        if genai is None:
            self._on_error("google-generativeai is not installed. AI responses are disabled.")
            return
        if not config.GEMINI_API_KEY or config.GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
            self._on_error("No Gemini API key set. Add GEMINI_API_KEY to your environment.")
            return
        try:
            genai.configure(api_key=config.GEMINI_API_KEY)
            self.gemini_model = genai.GenerativeModel(
                model_name=config.GEMINI_MODEL,
                system_instruction=config.SYSTEM_PERSONA_PROMPT,
            )
        except Exception as exc:  # pragma: no cover - defensive
            self._on_error(f"Could not initialize Gemini AI: {exc}")

    # ----------------------------------------------------------------
    # PUBLIC CONTROL API (called from the GUI / main thread)
    # ----------------------------------------------------------------

    def start_listening(self, wake_word_gated: bool = True) -> None:
        """Start the background listening loop. Safe to call multiple times."""
        if self._running:
            return
        if self.recognizer is None or self.microphone is None:
            self._on_error("Cannot start listening: no working microphone was found.")
            return

        self._wake_word_active = wake_word_gated
        self._running = True
        self._listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._listen_thread.start()
        self._set_status("Idle")

    def stop_listening(self) -> None:
        """Stop the background listening loop (assistant object stays alive)."""
        self._running = False
        self._set_status("Idle")

    def stop(self) -> None:
        """Full shutdown hook, e.g. triggered by the 'exit' voice command."""
        self._running = False

    def is_running(self) -> bool:
        return self._running

    def clear_conversation(self) -> None:
        self._conversation.clear()

    def set_language(self, language_code: str) -> None:
        if language_code in config.SUPPORTED_LANGUAGES:
            self._language = language_code

    def send_text_command(self, text: str) -> None:
        """
        Process a typed (non-voice) command through the same pipeline as
        spoken commands. Runs the (potentially slow) Gemini call on a
        background thread so the GUI stays responsive.
        """
        threading.Thread(target=self._process_text, args=(text,), daemon=True).start()

    # ----------------------------------------------------------------
    # BACKGROUND LISTENING LOOP
    # ----------------------------------------------------------------

    def _listen_loop(self) -> None:
        assert self.recognizer is not None and self.microphone is not None
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
        except Exception as exc:
            self._on_error(f"Microphone calibration failed: {exc}")
            self._running = False
            return

        while self._running:
            try:
                self._set_status("Listening...")
                with self.microphone as source:
                    audio = self.recognizer.listen(
                        source,
                        timeout=config.VOICE_CONFIG.listen_timeout,
                        phrase_time_limit=config.VOICE_CONFIG.phrase_time_limit,
                    )
            except sr.WaitTimeoutError:
                continue  # no speech detected in the timeout window; keep looping
            except Exception as exc:
                self._on_error(f"Listening error: {exc}")
                time.sleep(1)
                continue

            text = self._recognize_with_retry(audio)
            if not text:
                self._set_status("Idle")
                continue

            lowered = text.lower().strip()

            if self._wake_word_active:
                if config.WAKE_WORD in lowered:
                    # Strip the wake word and process whatever follows, if any.
                    remainder = lowered.split(config.WAKE_WORD, 1)[1].strip()
                    if remainder:
                        self._process_text(remainder, already_shown=False)
                    else:
                        self._on_message("ai", "Yes? I'm listening.")
                        self._speak("Yes? I'm listening.")
                    self._set_status("Idle")
                else:
                    self._set_status("Idle")
                    continue
            else:
                self._process_text(lowered, already_shown=False)
                self._set_status("Idle")

    def _recognize_with_retry(self, audio) -> Optional[str]:
        """Attempt speech-to-text with a few retries on ambiguous audio."""
        for attempt in range(config.VOICE_CONFIG.max_retries):
            try:
                return self.recognizer.recognize_google(
                    audio, language="hi-IN" if self._language == "hi" else "en-US"
                )
            except sr.UnknownValueError:
                if attempt == config.VOICE_CONFIG.max_retries - 1:
                    return None
                continue  # retry
            except sr.RequestError as exc:
                self._on_error(f"Speech recognition service error: {exc}")
                return None
        return None

    # ----------------------------------------------------------------
    # COMMAND / AI PROCESSING (shared by voice + typed input)
    # ----------------------------------------------------------------

    def _process_text(self, text: str, already_shown: bool = True) -> None:
        """Route recognized/typed text through built-in commands, else Gemini."""
        if not already_shown:
            self._on_message("user", text)

        self._set_status("Thinking...")

        reply = self._command_handler.handle(text)
        if reply is None:
            reply = self._ask_gemini(text)

        self._on_message("ai", reply)
        self._speak(reply)
        self._set_status("Idle")

    def _ask_gemini(self, text: str) -> str:
        if self.gemini_model is None:
            return (
                "I can't reach the Gemini AI service right now. Please check "
                "your API key in config.py or the GEMINI_API_KEY environment variable."
            )
        try:
            self._conversation.append({"role": "user", "parts": [text]})
            trimmed_history = self._conversation[-(config.CONVERSATION_CONTEXT_TURNS * 2):]

            chat = self.gemini_model.start_chat(history=trimmed_history[:-1])
            response = chat.send_message(text)
            reply_text = (response.text or "").strip() or "I'm not sure how to respond to that."

            self._conversation.append({"role": "model", "parts": [reply_text]})
            return reply_text
        except Exception as exc:
            self._on_error(f"Gemini AI error: {exc}")
            return "I ran into a problem reaching the AI service. Please try again in a moment."

    # ----------------------------------------------------------------
    # TEXT TO SPEECH
    # ----------------------------------------------------------------

    def _speak(self, text: str) -> None:
        if not text:
            return
        self._set_status("Speaking...")
        if self.tts_engine is None:
            return  # silently skip if TTS unavailable; text is still shown in GUI
        try:
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
        except Exception as exc:
            self._on_error(f"Text-to-speech error: {exc}")

    def set_speech_rate(self, rate: int) -> None:
        if self.tts_engine:
            self.tts_engine.setProperty("rate", rate)

    def set_speech_volume(self, volume: float) -> None:
        if self.tts_engine:
            self.tts_engine.setProperty("volume", max(0.0, min(1.0, volume)))

    def get_available_voices(self) -> List[str]:
        if not self.tts_engine:
            return []
        try:
            return [v.name for v in self.tts_engine.getProperty("voices")]
        except Exception:
            return []

    def set_voice_by_name(self, name: str) -> None:
        if not self.tts_engine:
            return
        try:
            for voice in self.tts_engine.getProperty("voices"):
                if voice.name == name:
                    self.tts_engine.setProperty("voice", voice.id)
                    return
        except Exception:
            pass

    def test_microphone(self) -> str:
        """Quick synchronous mic test used by the Settings window."""
        if self.recognizer is None or self.microphone is None:
            return "No microphone detected."
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                self.recognizer.listen(source, timeout=3, phrase_time_limit=3)
            return "Microphone is working correctly."
        except sr.WaitTimeoutError:
            return "Microphone detected, but no sound was captured in time."
        except Exception as exc:
            return f"Microphone test failed: {exc}"

    def test_gemini_api(self) -> str:
        """Quick synchronous API test used by the Settings window."""
        if self.gemini_model is None:
            return "Gemini API is not configured. Check your API key."
        try:
            response = self.gemini_model.generate_content("Reply with the single word: OK")
            if response and response.text:
                return "Gemini API connection successful."
            return "Gemini API responded, but with an empty result."
        except Exception as exc:
            return f"Gemini API test failed: {exc}"

    # ----------------------------------------------------------------
    # STATUS HELPER
    # ----------------------------------------------------------------

    def _set_status(self, status: str) -> None:
        self._on_status_change(status)
