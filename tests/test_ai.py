from types import SimpleNamespace

import httpx
import pytest
from google import genai
from google.genai.errors import APIError

from mitra.ai.gemini import GeminiAssistant
from mitra.errors import GeminiApiError, GeminiNetworkError


def test_gemini_api_failure_is_mapped_to_user_safe_error(monkeypatch):
    class Models:
        def generate_content(self, **_kwargs):
            raise APIError(503, {"error": "upstream unavailable"})

    monkeypatch.setattr(
        genai, "Client", lambda **_kwargs: SimpleNamespace(models=Models())
    )
    with pytest.raises(GeminiApiError, match="could not complete"):
        GeminiAssistant(api_key="test-key").generate("hello")


def test_gemini_network_failure_is_mapped_to_user_safe_error(monkeypatch):
    class Models:
        def generate_content(self, **_kwargs):
            raise httpx.ConnectError("network unavailable")

    monkeypatch.setattr(
        genai, "Client", lambda **_kwargs: SimpleNamespace(models=Models())
    )
    with pytest.raises(GeminiNetworkError, match="could not be reached"):
        GeminiAssistant(api_key="test-key").generate("hello")
