"""
gui.py
======
The complete CustomTkinter interface for AURA AI: a dark, neon
blue/purple, glassmorphism-inspired layout with three panels
(identity/status, animated microphone, conversation history), plus a
Settings window for voice/theme configuration.

All callbacks coming from the assistant's background thread are marshalled
back onto the Tkinter main thread via `self.after(...)` -- Tkinter widgets
must only ever be touched from the main thread.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk

import config
import utils
from assistant import AuraAssistant

GUI = config.GUI_CONFIG


class ChatBubble(ctk.CTkFrame):
    """A single chat message bubble, colored by sender."""

    def __init__(self, master, sender: str, text: str, **kwargs):
        is_user = sender == "user"
        bubble_color = GUI.color_user_bubble if is_user else GUI.color_ai_bubble
        super().__init__(master, fg_color=bubble_color, corner_radius=14, **kwargs)

        label_name = "You" if is_user else config.ASSISTANT_NAME
        name_color = GUI.color_neon_blue if is_user else GUI.color_neon_purple

        header = ctk.CTkLabel(
            self,
            text=f"{label_name} · {utils.get_current_time()}",
            font=(GUI.font_family, 11, "bold"),
            text_color=name_color,
            anchor="w",
        )
        header.pack(fill="x", padx=12, pady=(8, 0))

        body = ctk.CTkLabel(
            self,
            text=text,
            font=(GUI.font_family, 13),
            text_color=GUI.color_text_primary,
            anchor="w",
            justify="left",
            wraplength=340,
        )
        body.pack(fill="x", padx=12, pady=(2, 10))


class AnimatedMic(ctk.CTkCanvas):
    """
    A pulsing microphone visualization drawn with pure canvas shapes
    (no external image assets required). The pulse animation speed and
    color react to the current assistant status.
    """

    STATUS_COLORS = {
        "Idle": GUI.color_idle,
        "Listening...": GUI.color_neon_blue,
        "Thinking...": GUI.color_warning,
        "Speaking...": GUI.color_neon_purple,
    }

    def __init__(self, master, size: int = 260, **kwargs):
        super().__init__(
            master, width=size, height=size, bg=GUI.color_bg_panel, highlightthickness=0, **kwargs
        )
        self._size = size
        self._center = size / 2
        self._status = "Idle"
        self._phase = 0.0
        self._active = True
        self._draw()
        self._animate()

    def set_status(self, status: str) -> None:
        self._status = status if status in self.STATUS_COLORS else "Idle"

    def stop(self) -> None:
        self._active = False

    def _draw(self) -> None:
        self.delete("all")
        c = self._center
        base_color = self.STATUS_COLORS.get(self._status, GUI.color_idle)

        # Pulsing outer rings -- amplitude/speed depends on status
        speed = {"Idle": 0.02, "Listening...": 0.12, "Thinking...": 0.08, "Speaking...": 0.18}
        step = speed.get(self._status, 0.02)
        self._phase += step

        for i in range(3):
            pulse = (math.sin(self._phase - i * 0.6) + 1) / 2  # 0..1
            radius = 70 + i * 26 + pulse * 14
            alpha_ring = max(0.15, 0.5 - i * 0.15)
            color = self._blend(base_color, GUI.color_bg_panel, alpha_ring)
            self.create_oval(
                c - radius, c - radius, c + radius, c + radius,
                outline=color, width=2,
            )

        # Central mic body (rounded rectangle + arc "base")
        mic_w, mic_h = 46, 78
        self.create_rectangle(
            c - mic_w / 2, c - mic_h / 2, c + mic_w / 2, c + mic_h / 2 - 20,
            fill=base_color, outline="", width=0,
        )
        self.create_oval(
            c - mic_w / 2, c - mic_h / 2 - mic_w / 2 + 12, c + mic_w / 2, c - mic_h / 2 + mic_w / 2 + 12,
            fill=base_color, outline="",
        )
        self.create_arc(
            c - 40, c - 10, c + 40, c + 55,
            start=200, extent=140, style="arc", outline=base_color, width=5,
        )
        self.create_line(c, c + 45, c, c + 65, fill=base_color, width=5, capstyle="round")
        self.create_line(c - 22, c + 65, c + 22, c + 65, fill=base_color, width=5, capstyle="round")

    @staticmethod
    def _blend(hex_color: str, bg_hex: str, alpha: float) -> str:
        """Blend a foreground color toward the background to fake opacity."""
        fc = tuple(int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
        bc = tuple(int(bg_hex[i : i + 2], 16) for i in (1, 3, 5))
        blended = tuple(int(bc[i] + (fc[i] - bc[i]) * alpha) for i in range(3))
        return f"#{blended[0]:02x}{blended[1]:02x}{blended[2]:02x}"

    def _animate(self) -> None:
        if not self._active:
            return
        self._draw()
        self.after(45, self._animate)


class SettingsWindow(ctk.CTkToplevel):
    """Modal-ish settings window: theme, voice selection, speech rate, tests."""

    def __init__(self, master: "AuraApp"):
        super().__init__(master)
        self.master_app = master
        self.title("AURA AI · Settings")
        self.geometry("460x520")
        self.configure(fg_color=GUI.color_bg_primary)
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(
            self, text="Settings", font=(GUI.font_family_heading, 20, "bold"),
            text_color=GUI.color_text_primary,
        ).pack(pady=(20, 10))

        # Appearance mode
        self._section_label("Appearance")
        self.appearance_var = tk.StringVar(value=ctk.get_appearance_mode())
        ctk.CTkSegmentedButton(
            self, values=["Dark", "Light"], variable=self.appearance_var,
            command=self._change_appearance,
        ).pack(pady=(0, 16), padx=24, fill="x")

        # Language
        self._section_label("Language")
        self.language_var = tk.StringVar(value="English" if config.DEFAULT_LANGUAGE == "en" else "Hindi")
        ctk.CTkSegmentedButton(
            self, values=["English", "Hindi"], variable=self.language_var,
            command=self._change_language,
        ).pack(pady=(0, 16), padx=24, fill="x")

        # Voice selection
        self._section_label("Voice")
        voices = master.assistant.get_available_voices() or ["Default"]
        self.voice_var = tk.StringVar(value=voices[0])
        ctk.CTkOptionMenu(self, values=voices, variable=self.voice_var, command=self._change_voice).pack(
            pady=(0, 16), padx=24, fill="x"
        )

        # Speech rate slider
        self._section_label("Speech Speed")
        self.rate_slider = ctk.CTkSlider(
            self, from_=100, to=260, number_of_steps=32, command=self._change_rate
        )
        self.rate_slider.set(config.VOICE_CONFIG.tts_rate)
        self.rate_slider.pack(pady=(0, 16), padx=24, fill="x")

        # Test buttons
        self._section_label("Diagnostics")
        test_frame = ctk.CTkFrame(self, fg_color="transparent")
        test_frame.pack(fill="x", padx=24, pady=(0, 10))
        ctk.CTkButton(test_frame, text="🎙 Test Microphone", command=self._test_mic).pack(
            side="left", expand=True, fill="x", padx=(0, 6)
        )
        ctk.CTkButton(test_frame, text="🔌 Test Gemini API", command=self._test_api).pack(
            side="left", expand=True, fill="x", padx=(6, 0)
        )

        self.result_label = ctk.CTkLabel(
            self, text="", font=(GUI.font_family, 12), text_color=GUI.color_text_secondary, wraplength=400
        )
        self.result_label.pack(pady=(6, 10), padx=24)

        ctk.CTkButton(self, text="Close", fg_color=GUI.color_neon_purple_dark, command=self.destroy).pack(
            pady=10
        )

    def _section_label(self, text: str) -> None:
        ctk.CTkLabel(
            self, text=text, font=(GUI.font_family, 13, "bold"), text_color=GUI.color_neon_blue, anchor="w"
        ).pack(fill="x", padx=24, pady=(6, 4))

    def _change_appearance(self, value: str) -> None:
        ctk.set_appearance_mode(value.lower())

    def _change_language(self, value: str) -> None:
        code = "en" if value == "English" else "hi"
        self.master_app.assistant.set_language(code)

    def _change_voice(self, value: str) -> None:
        self.master_app.assistant.set_voice_by_name(value)

    def _change_rate(self, value: float) -> None:
        self.master_app.assistant.set_speech_rate(int(value))

    def _test_mic(self) -> None:
        self.result_label.configure(text="Testing microphone... please speak.")
        self.after(100, self._run_mic_test)

    def _run_mic_test(self) -> None:
        result = self.master_app.assistant.test_microphone()
        self.result_label.configure(text=result)

    def _test_api(self) -> None:
        self.result_label.configure(text="Testing Gemini API connection...")
        self.after(100, self._run_api_test)

    def _run_api_test(self) -> None:
        result = self.master_app.assistant.test_gemini_api()
        self.result_label.configure(text=result)


class AuraApp(ctk.CTk):
    """Top-level application window: wires the GUI to `AuraAssistant`."""

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode(GUI.default_appearance)
        ctk.set_default_color_theme(GUI.default_color_theme)

        self.title(GUI.window_title)
        self.geometry(f"{GUI.window_width}x{GUI.window_height}")
        self.minsize(GUI.min_width, GUI.min_height)
        self.configure(fg_color=GUI.color_bg_primary)

        self.assistant = AuraAssistant(
            on_status_change=self._threadsafe_status,
            on_message=self._threadsafe_message,
            on_error=self._threadsafe_error,
        )

        self._build_layout()
        self._tick_clock()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------
    # LAYOUT
    # ------------------------------------------------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=260)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0, minsize=360)
        self.grid_rowconfigure(0, weight=1)

        self._build_left_panel()
        self._build_center_panel()
        self._build_right_panel()

    # ---- LEFT PANEL --------------------------------------------------

    def _build_left_panel(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=GUI.color_bg_panel, corner_radius=0)
        panel.grid(row=0, column=0, sticky="nsew")

        # Logo (drawn, no external asset required)
        logo_canvas = ctk.CTkCanvas(panel, width=110, height=110, bg=GUI.color_bg_panel, highlightthickness=0)
        logo_canvas.pack(pady=(36, 6))
        logo_canvas.create_oval(6, 6, 104, 104, outline=GUI.color_neon_blue, width=4)
        logo_canvas.create_oval(22, 22, 88, 88, outline=GUI.color_neon_purple, width=3)
        logo_canvas.create_text(
            55, 56, text="A", font=(GUI.font_family_heading, 34, "bold"), fill=GUI.color_text_primary
        )

        ctk.CTkLabel(
            panel, text=config.ASSISTANT_NAME, font=(GUI.font_family_heading, 24, "bold"),
            text_color=GUI.color_text_primary,
        ).pack(pady=(4, 0))

        ctk.CTkLabel(
            panel, text="Intelligent Voice Assistant", font=(GUI.font_family, 12),
            text_color=GUI.color_text_secondary,
        ).pack(pady=(0, 24))

        divider(panel)

        # Status card
        status_card = ctk.CTkFrame(panel, fg_color=GUI.color_bg_panel_light, corner_radius=14)
        status_card.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            status_card, text="STATUS", font=(GUI.font_family, 11, "bold"),
            text_color=GUI.color_text_secondary,
        ).pack(anchor="w", padx=16, pady=(14, 0))

        self.status_label = ctk.CTkLabel(
            status_card, text="Idle", font=(GUI.font_family, 18, "bold"), text_color=GUI.color_idle
        )
        self.status_label.pack(anchor="w", padx=16, pady=(2, 14))

        # Time / date card
        info_card = ctk.CTkFrame(panel, fg_color=GUI.color_bg_panel_light, corner_radius=14)
        info_card.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkLabel(
            info_card, text="TIME", font=(GUI.font_family, 11, "bold"), text_color=GUI.color_text_secondary
        ).pack(anchor="w", padx=16, pady=(14, 0))
        self.time_label = ctk.CTkLabel(
            info_card, text=utils.get_current_time(), font=(GUI.font_family, 22, "bold"),
            text_color=GUI.color_neon_blue,
        )
        self.time_label.pack(anchor="w", padx=16)

        ctk.CTkLabel(
            info_card, text="DATE", font=(GUI.font_family, 11, "bold"), text_color=GUI.color_text_secondary
        ).pack(anchor="w", padx=16, pady=(10, 0))
        self.date_label = ctk.CTkLabel(
            info_card, text=utils.get_current_date(), font=(GUI.font_family, 13),
            text_color=GUI.color_text_primary,
        )
        self.date_label.pack(anchor="w", padx=16, pady=(0, 14))

        # Spacer pushes the settings/exit buttons to the bottom
        ctk.CTkFrame(panel, fg_color="transparent").pack(expand=True, fill="both")

        ctk.CTkButton(
            panel, text="⚙  Settings", fg_color=GUI.color_bg_panel_light,
            hover_color=GUI.color_neon_purple_dark, command=self._open_settings,
        ).pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkButton(
            panel, text="⏻  Exit", fg_color=GUI.color_danger, hover_color="#c23652",
            command=self._on_close,
        ).pack(fill="x", padx=20, pady=(0, 24))

    # ---- CENTER PANEL -------------------------------------------------

    def _build_center_panel(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=GUI.color_bg_primary, corner_radius=0)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_rowconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=0)
        panel.grid_columnconfigure(0, weight=1)

        mic_frame = ctk.CTkFrame(panel, fg_color=GUI.color_bg_panel, corner_radius=24)
        mic_frame.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
        mic_frame.grid_rowconfigure(0, weight=1)
        mic_frame.grid_columnconfigure(0, weight=1)

        self.mic_widget = AnimatedMic(mic_frame, size=280)
        self.mic_widget.grid(row=0, column=0, pady=(10, 6))

        self.status_big_label = ctk.CTkLabel(
            mic_frame, text="Idle", font=(GUI.font_family_heading, 22, "bold"),
            text_color=GUI.color_idle,
        )
        self.status_big_label.grid(row=1, column=0, pady=(0, 6))

        self.wake_word_label = ctk.CTkLabel(
            mic_frame, text=f'Say "{config.WAKE_WORD.title()}" to begin',
            font=(GUI.font_family, 13), text_color=GUI.color_text_secondary,
        )
        self.wake_word_label.grid(row=2, column=0, pady=(0, 20))

        # Control buttons + typed-input row
        controls = ctk.CTkFrame(panel, fg_color="transparent")
        controls.grid(row=1, column=0, sticky="ew", padx=30, pady=(0, 24))
        controls.grid_columnconfigure((0, 1, 2), weight=1)

        self.start_btn = ctk.CTkButton(
            controls, text="🎤 Start Listening", fg_color=GUI.color_neon_blue,
            hover_color="#2e86ff", command=self._start_listening,
        )
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=4, pady=4)

        self.stop_btn = ctk.CTkButton(
            controls, text="⏹ Stop Listening", fg_color=GUI.color_bg_panel_light,
            hover_color=GUI.color_danger, command=self._stop_listening,
        )
        self.stop_btn.grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        self.clear_btn = ctk.CTkButton(
            controls, text="🗑 Clear Chat", fg_color=GUI.color_bg_panel_light,
            hover_color=GUI.color_neon_purple_dark, command=self._clear_chat,
        )
        self.clear_btn.grid(row=0, column=2, sticky="ew", padx=4, pady=4)

        type_row = ctk.CTkFrame(panel, fg_color="transparent")
        type_row.grid(row=2, column=0, sticky="ew", padx=30, pady=(0, 24))
        type_row.grid_columnconfigure(0, weight=1)

        self.text_entry = ctk.CTkEntry(
            type_row, placeholder_text="Type a command instead of speaking…",
            fg_color=GUI.color_bg_panel, border_color=GUI.color_neon_purple,
        )
        self.text_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.text_entry.bind("<Return>", lambda _e: self._send_typed_command())

        ctk.CTkButton(type_row, text="Send", width=80, command=self._send_typed_command).grid(
            row=0, column=1
        )

    # ---- RIGHT PANEL ---------------------------------------------------

    def _build_right_panel(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=GUI.color_bg_panel, corner_radius=0)
        panel.grid(row=0, column=2, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel, text="Conversation History", font=(GUI.font_family_heading, 16, "bold"),
            text_color=GUI.color_text_primary,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 10))

        self.chat_scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.chat_scroll.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        self._append_bubble("ai", f"{utils.get_greeting()}! I'm {config.ASSISTANT_NAME}. How can I help you today?")

    # ------------------------------------------------------------
    # ACTIONS
    # ------------------------------------------------------------

    def _start_listening(self) -> None:
        self.assistant.start_listening(wake_word_gated=True)

    def _stop_listening(self) -> None:
        self.assistant.stop_listening()

    def _clear_chat(self) -> None:
        for child in self.chat_scroll.winfo_children():
            child.destroy()
        self.assistant.clear_conversation()
        self._append_bubble("ai", "Chat cleared. How can I help you now?")

    def _send_typed_command(self) -> None:
        text = self.text_entry.get().strip()
        if not text:
            return
        self.text_entry.delete(0, "end")
        self._append_bubble("user", text)
        self.assistant.send_text_command(text)

    def _open_settings(self) -> None:
        SettingsWindow(self)

    def _on_close(self) -> None:
        self.assistant.stop()
        self.mic_widget.stop()
        self.destroy()

    # ------------------------------------------------------------
    # THREAD-SAFE CALLBACKS (invoked from AuraAssistant's worker thread)
    # ------------------------------------------------------------

    def _threadsafe_status(self, status: str) -> None:
        self.after(0, self._update_status, status)

    def _threadsafe_message(self, sender: str, text: str) -> None:
        self.after(0, self._append_bubble, sender, text)

    def _threadsafe_error(self, message: str) -> None:
        self.after(0, self._show_error, message)

    def _update_status(self, status: str) -> None:
        self.status_label.configure(text=status)
        self.status_big_label.configure(text=status)
        color = AnimatedMic.STATUS_COLORS.get(status, GUI.color_idle)
        self.status_label.configure(text_color=color)
        self.status_big_label.configure(text_color=color)
        self.mic_widget.set_status(status)

    def _append_bubble(self, sender: str, text: str) -> None:
        bubble = ChatBubble(self.chat_scroll, sender, text)
        bubble.grid(sticky="e" if sender == "user" else "w", pady=6, padx=6)
        self.chat_scroll.update_idletasks()
        self.chat_scroll._parent_canvas.yview_moveto(1.0)

    def _show_error(self, message: str) -> None:
        self._append_bubble("ai", f"⚠ {message}")

    # ------------------------------------------------------------
    # CLOCK TICK
    # ------------------------------------------------------------

    def _tick_clock(self) -> None:
        self.time_label.configure(text=utils.get_current_time())
        self.date_label.configure(text=utils.get_current_date())
        self.after(1000, self._tick_clock)


def divider(master) -> None:
    """A thin horizontal divider line for visual separation."""
    ctk.CTkFrame(master, fg_color=GUI.color_neon_purple_dark, height=2, corner_radius=0).pack(
        fill="x", padx=20, pady=(0, 4)
    )
