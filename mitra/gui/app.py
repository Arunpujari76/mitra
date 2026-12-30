"""CustomTkinter login/welcome screen and assistant dashboard."""

import json
import re
import threading
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from mitra.config import API_HOST, API_PORT
from mitra.speech.recognition import SpeechInputError, contains_wake_phrase, listen_once
from mitra.speech.voice import VoiceOutput

API_BASE = f"http://{API_HOST}:{API_PORT}"


def api_request(path: str, method: str = "GET", data: dict | None = None) -> dict:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    request = Request(
        API_BASE + path,
        data=body,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("detail", {})
            message = detail.get("message", str(detail)) if isinstance(detail, dict) else str(detail)
        except (json.JSONDecodeError, UnicodeDecodeError):
            message = f"API returned HTTP {exc.code}."
        raise RuntimeError(message) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("The local MITRA API is unavailable.") from exc


class MitraDesktopApp:
    def __init__(self):
        import customtkinter as ctk

        self.ctk = ctk
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.root = ctk.CTk()
        self.root.title("MITRA AI")
        self.root.geometry("1100x720")
        self.root.minsize(850, 600)
        self.voice = VoiceOutput()
        self.language = ctk.StringVar(value="English")
        self._show_welcome()

    def run(self) -> None:
        self.root.mainloop()

    def _clear(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()

    def _show_welcome(self) -> None:
        self._clear()
        frame = self.ctk.CTkFrame(self.root, corner_radius=18)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        self.ctk.CTkLabel(frame, text="MITRA", font=self.ctk.CTkFont(size=32, weight="bold")).pack(
            padx=48, pady=(36, 8)
        )
        self.ctk.CTkLabel(
            frame, text="Your local AI desktop assistant", font=self.ctk.CTkFont(size=15)
        ).pack(padx=30, pady=(0, 20))
        self.name_entry = self.ctk.CTkEntry(frame, placeholder_text="Your name", width=300)
        self.name_entry.pack(padx=30, pady=8)
        self.ctk.CTkButton(frame, text="Sign in", command=self._show_dashboard).pack(
            padx=30, pady=(8, 36)
        )

    def _show_dashboard(self) -> None:
        self._clear()
        name = self.name_entry.get().strip() or "there"
        header = self.ctk.CTkFrame(self.root, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 8))
        self.ctk.CTkLabel(
            header,
            text=f"Hello, {name}",
            font=self.ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")
        self.status_label = self.ctk.CTkLabel(header, text="Connecting to local assistant...")
        self.status_label.pack(side="right")

        body = self.ctk.CTkFrame(self.root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=8)
        sidebar = self.ctk.CTkFrame(body, width=260)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        sidebar.pack_propagate(False)
        self.ctk.CTkLabel(sidebar, text="Voice", font=self.ctk.CTkFont(size=17, weight="bold")).pack(
            padx=12, pady=(14, 6), anchor="w"
        )
        self.ctk.CTkLabel(
            sidebar, text="Say “Hey Mitra” after starting a listen.", wraplength=220, justify="left"
        ).pack(padx=12, pady=(0, 8), anchor="w")
        self.ctk.CTkOptionMenu(
            sidebar, values=["English", "Kannada"], variable=self.language
        ).pack(padx=12, pady=6, fill="x")
        self.ctk.CTkButton(sidebar, text="Listen once", command=self._listen).pack(
            padx=12, pady=6, fill="x"
        )

        self.ctk.CTkLabel(sidebar, text="Command history", font=self.ctk.CTkFont(size=17, weight="bold")).pack(
            padx=12, pady=(18, 6), anchor="w"
        )
        self.history_box = self.ctk.CTkTextbox(sidebar, height=160, wrap="word")
        self.history_box.pack(fill="x", padx=12, pady=(0, 8))
        self.ctk.CTkButton(sidebar, text="Refresh history", command=self._refresh_history).pack(
            padx=12, pady=4, fill="x"
        )

        self.ctk.CTkLabel(sidebar, text="Saved memories", font=self.ctk.CTkFont(size=17, weight="bold")).pack(
            padx=12, pady=(16, 6), anchor="w"
        )
        self.memory_entry = self.ctk.CTkEntry(sidebar, placeholder_text="Save a note")
        self.memory_entry.pack(padx=12, pady=4, fill="x")
        self.ctk.CTkButton(sidebar, text="Save memory", command=self._save_memory).pack(
            padx=12, pady=4, fill="x"
        )
        self.memory_box = self.ctk.CTkScrollableFrame(sidebar, height=120)
        self.memory_box.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        chat_frame = self.ctk.CTkFrame(body)
        chat_frame.pack(side="left", fill="both", expand=True)
        self.chat_box = self.ctk.CTkTextbox(chat_frame, wrap="word", state="disabled")
        self.chat_box.pack(fill="both", expand=True, padx=12, pady=12)
        compose = self.ctk.CTkFrame(chat_frame, fg_color="transparent")
        compose.pack(fill="x", padx=12, pady=(0, 12))
        self.message_entry = self.ctk.CTkEntry(compose, placeholder_text="Type a message...")
        self.message_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.message_entry.bind("<Return>", lambda _event: self._send_message())
        self.ctk.CTkButton(compose, text="Send", width=90, command=self._send_message).pack(
            side="right"
        )
        self._refresh_status()
        self._refresh_history()
        self._refresh_memories()

    def _append_chat(self, speaker: str, message: str) -> None:
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", f"{speaker}: {message}\n\n")
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def _send_message(self, text: str | None = None) -> None:
        message = (text if text is not None else self.message_entry.get()).strip()
        if not message:
            return
        if text is None:
            self.message_entry.delete(0, "end")
        self._append_chat("You", message)
        language = "kn-IN" if self.language.get() == "Kannada" else "en-US"

        def send() -> None:
            try:
                response = api_request("/chat", "POST", {"text": message, "language": language})[
                    "response"
                ]
                self.root.after(0, self._append_chat, "MITRA", response)
                self.voice.speak(response)
            except RuntimeError as exc:
                self.root.after(0, self._append_chat, "MITRA", f"Error: {exc}")
            self.root.after(0, self._refresh_history)

        threading.Thread(target=send, daemon=True).start()

    def _listen(self) -> None:
        self.status_label.configure(text="Listening...")
        language = "kn-IN" if self.language.get() == "Kannada" else "en-US"

        def listen() -> None:
            try:
                transcript = listen_once(language)
                if not contains_wake_phrase(transcript):
                    self.root.after(
                        0, self._append_chat, "MITRA", "Wake phrase not detected; say “Hey Mitra” to continue."
                    )
                else:
                    cleaned = re.sub(
                        r"\bhey\s+mitra\b", "", transcript, count=1, flags=re.IGNORECASE
                    ).strip(" ,.!?")
                    if cleaned:
                        self.root.after(0, self._send_message, cleaned)
                    else:
                        self.root.after(0, self._append_chat, "MITRA", "I heard the wake phrase. Please say a request.")
            except SpeechInputError as exc:
                self.root.after(0, self._append_chat, "MITRA", str(exc))
            finally:
                self.root.after(0, lambda: self.status_label.configure(text="Ready"))

        threading.Thread(target=listen, daemon=True).start()

    def _refresh_status(self) -> None:
        def refresh() -> None:
            try:
                status = api_request("/health")
                text = "Online" if status["status"] == "ok" else "Unavailable"
                if not status["assistant_configured"]:
                    text += " · Gemini key missing"
            except RuntimeError:
                text = "Local API unavailable"
            self.root.after(0, lambda: self.status_label.configure(text=text))

        threading.Thread(target=refresh, daemon=True).start()

    def _refresh_history(self) -> None:
        try:
            items = api_request("/history?limit=20")["items"]
            lines = [f'{item["status"].upper()}: {item["command"]}' for item in items]
            self.history_box.configure(state="normal")
            self.history_box.delete("1.0", "end")
            self.history_box.insert("end", "\n".join(lines))
            self.history_box.configure(state="disabled")
        except RuntimeError as exc:
            self.history_box.configure(state="normal")
            self.history_box.delete("1.0", "end")
            self.history_box.insert("end", f"History unavailable: {exc}")
            self.history_box.configure(state="disabled")

    def _save_memory(self) -> None:
        content = self.memory_entry.get().strip()
        if not content:
            return
        try:
            api_request("/memory", "POST", {"content": content})
            self.memory_entry.delete(0, "end")
            self._refresh_memories()
        except RuntimeError as exc:
            self._append_chat("MITRA", f"Could not save memory: {exc}")

    def _refresh_memories(self) -> None:
        try:
            items = api_request("/memory")["items"]
            for child in self.memory_box.winfo_children():
                child.destroy()
            for item in items:
                row = self.ctk.CTkFrame(self.memory_box)
                row.pack(fill="x", pady=3)
                self.ctk.CTkLabel(row, text=item["content"], wraplength=155, justify="left").pack(
                    side="left", padx=5, pady=5, fill="x", expand=True
                )
                self.ctk.CTkButton(
                    row,
                    text="×",
                    width=28,
                    command=lambda item_id=item["id"]: self._delete_memory(item_id),
                ).pack(side="right", padx=4)
        except RuntimeError as exc:
            for child in self.memory_box.winfo_children():
                child.destroy()
            self.ctk.CTkLabel(
                self.memory_box, text=f"Memories unavailable: {exc}", wraplength=190
            ).pack(anchor="w", padx=5, pady=5)

    def _delete_memory(self, memory_id: int) -> None:
        try:
            api_request(f"/memory/{memory_id}", "DELETE")
            self._refresh_memories()
        except RuntimeError as exc:
            self._append_chat("MITRA", f"Could not delete memory: {exc}")
