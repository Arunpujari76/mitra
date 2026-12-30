import pytest

from mitra.actions.executor import ActionExecutor
from mitra.errors import InvalidActionInput


def test_open_url_allows_only_valid_http_urls():
    opened = []
    executor = ActionExecutor(open_browser=lambda url: opened.append(url) or True)

    result = executor.execute("open_url", {"url": "https://example.com/path"})
    assert result["opened"] is True
    assert opened == ["https://example.com/path"]

    for url in (
        "file:///C:/Windows/win.ini",
        "javascript:alert(1)",
        "https://user@host/",
        "https://host:invalid/",
        "https://host/a path",
    ):
        with pytest.raises(InvalidActionInput):
            executor.execute("open_url", {"url": url})


def test_system_info_action_is_read_only_and_takes_no_parameters():
    executor = ActionExecutor(system_info=lambda: {"cpu_percent": 1})
    assert executor.execute("get_system_info", {}) == {"cpu_percent": 1}
    with pytest.raises(InvalidActionInput):
        executor.execute("get_system_info", {"command": "anything"})
