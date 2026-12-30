"""Small allow-list of safe desktop actions; no shell or arbitrary system control."""

from typing import Any, Callable
from urllib.parse import urlsplit
import webbrowser

from mitra.errors import ActionExecutionError, InvalidActionInput
from mitra.system_monitor import get_system_info


class ActionExecutor:
    def __init__(
        self,
        open_browser: Callable[[str], bool] = webbrowser.open,
        system_info: Callable[[], dict[str, Any]] = get_system_info,
    ):
        self._open_browser = open_browser
        self._system_info = system_info

    def execute(self, action: str, parameters: dict[str, Any]) -> dict[str, Any]:
        if action == "open_url":
            if set(parameters) != {"url"} or not isinstance(parameters["url"], str):
                raise InvalidActionInput("open_url requires only a url string.")
            url = parameters["url"].strip()
            try:
                parsed = urlsplit(url)
                _ = parsed.port
            except ValueError as exc:
                raise InvalidActionInput(
                    "Only complete http:// or https:// URLs are allowed."
                ) from exc
            if (
                any(ord(character) < 32 or character.isspace() for character in url)
                or parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
            ):
                raise InvalidActionInput("Only complete http:// or https:// URLs are allowed.")
            if not self._open_browser(url):
                raise ActionExecutionError("The system browser did not accept the URL.")
            return {"opened": True, "url": url}

        if action == "get_system_info":
            if parameters:
                raise InvalidActionInput("get_system_info does not accept parameters.")
            return self._system_info()

        raise InvalidActionInput("This action is not supported.")
