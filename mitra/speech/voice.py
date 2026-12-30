"""Best-effort pyttsx3 text-to-speech integration."""

import logging

logger = logging.getLogger(__name__)


class VoiceOutput:
    def speak(self, text: str) -> bool:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            logger.exception("Text-to-speech is unavailable")
            return False
