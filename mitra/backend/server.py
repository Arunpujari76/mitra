"""Runs the local API in a background thread for the desktop application."""

import socket
import threading
import time
from urllib.error import URLError
from urllib.request import urlopen

import uvicorn

from mitra.config import API_HOST, API_PORT
from mitra.backend.app import app


class BackendServer:
    def __init__(self):
        self.server = uvicorn.Server(
            uvicorn.Config(app, host=API_HOST, port=API_PORT, log_level="warning")
        )
        self.thread = threading.Thread(target=self.server.run, name="mitra-api", daemon=True)

    def start(self, timeout: float = 10.0) -> None:
        self.thread.start()
        deadline = time.monotonic() + timeout
        health_url = f"http://{API_HOST}:{API_PORT}/health"
        while time.monotonic() < deadline:
            if not self.thread.is_alive():
                raise RuntimeError("The local API server exited during startup.")
            try:
                with urlopen(health_url, timeout=0.5) as response:
                    if response.status == 200:
                        return
            except (OSError, URLError, TimeoutError):
                time.sleep(0.1)
        self.server.should_exit = True
        self.thread.join(timeout=5)
        raise RuntimeError(f"The local API did not become ready at {health_url}.")

    def stop(self) -> None:
        self.server.should_exit = True
        if self.thread.is_alive():
            self.thread.join(timeout=5)
