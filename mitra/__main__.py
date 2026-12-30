"""Start the MITRA desktop app and its local API."""

from mitra.backend.server import BackendServer
from mitra.gui.app import MitraDesktopApp


def main() -> None:
    backend = BackendServer()
    backend.start()
    try:
        MitraDesktopApp().run()
    finally:
        backend.stop()


if __name__ == "__main__":
    main()
