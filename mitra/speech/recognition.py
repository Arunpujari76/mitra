"""Optional, user-triggered microphone recognition with a wake-phrase gate."""

import logging
import re

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"en-US", "kn-IN"}
WAKE_PHRASE = "hey mitra"


class SpeechInputError(RuntimeError):
    """A user-safe explanation for unavailable or unsuccessful speech input."""


def contains_wake_phrase(text: str) -> bool:
    normalized = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return re.search(r"\bhey\s+mitra\b", normalized) is not None


def listen_once(language: str = "en-US", timeout: int = 5, phrase_time_limit: int = 12) -> str:
    if language not in SUPPORTED_LANGUAGES:
        raise SpeechInputError("Speech input is available only for English or Kannada.")
    try:
        import speech_recognition as sr
    except ImportError as exc:
        raise SpeechInputError(
            "Speech recognition is not installed. Use text input or install project dependencies."
        ) from exc

    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.25)
            audio = recognizer.listen(
                source, timeout=timeout, phrase_time_limit=phrase_time_limit
            )
        return recognizer.recognize_google(audio, language=language)
    except sr.WaitTimeoutError as exc:
        raise SpeechInputError("No speech was detected before the listening timeout.") from exc
    except sr.UnknownValueError as exc:
        raise SpeechInputError("The speech service could not understand that audio.") from exc
    except sr.RequestError as exc:
        logger.warning("Speech recognition service failed: %s", exc)
        raise SpeechInputError(
            "The speech recognition service is unavailable. Check the network or use text input."
        ) from exc
    except (AttributeError, OSError) as exc:
        logger.info("Microphone support is unavailable: %s", exc)
        raise SpeechInputError(
            "A microphone backend is unavailable. Install a compatible PyAudio package or use text input."
        ) from exc
