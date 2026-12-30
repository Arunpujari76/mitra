"""Google Gemini conversational response provider."""

import logging

import httpx

from mitra.config import GEMINI_API_KEY, GEMINI_MODEL
from mitra.errors import (
    GeminiApiError,
    GeminiNetworkError,
    GeminiUnavailableError,
    MissingApiKeyError,
)

logger = logging.getLogger(__name__)


class GeminiAssistant:
    def __init__(self, api_key: str | None = GEMINI_API_KEY, model: str = GEMINI_MODEL):
        self.api_key = api_key.strip() if api_key else None
        self.model = model

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def generate(self, text: str, language: str = "en-US") -> str:
        if not self.api_key:
            raise MissingApiKeyError(
                "Gemini is not configured. Add GEMINI_API_KEY to your local .env file."
            )

        try:
            from google import genai
            from google.genai.errors import APIError
        except ImportError as exc:
            logger.exception("Google GenAI SDK is unavailable")
            raise GeminiUnavailableError(
                "The Google GenAI SDK is unavailable. Install the project dependencies."
            ) from exc

        language_name = "Kannada" if language == "kn-IN" else "English"
        prompt = (
            f"Reply helpfully and concisely in {language_name}. "
            "Do not claim to have performed desktop actions. "
            f"\n\nUser: {text}"
        )
        try:
            client = genai.Client(api_key=self.api_key)
            result = client.models.generate_content(model=self.model, contents=prompt)
        except APIError as exc:
            logger.warning("Gemini API request failed: %s", exc)
            raise GeminiApiError("Gemini could not complete the request. Check the API response and key.") from exc
        except (httpx.RequestError, TimeoutError, OSError) as exc:
            logger.warning("Gemini network request failed: %s", exc)
            raise GeminiNetworkError(
                "Gemini could not be reached. Check the network connection and try again."
            ) from exc

        response_text = getattr(result, "text", None)
        if not response_text or not response_text.strip():
            raise GeminiApiError("Gemini returned an empty response. Please try again.")
        return response_text.strip()
