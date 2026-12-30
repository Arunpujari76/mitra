"""Application configuration loaded from environment variables and .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


API_HOST = "127.0.0.1"
API_PORT = int(os.getenv("MITRA_API_PORT", "8765"))
DATABASE_PATH = Path(os.getenv("MITRA_DATABASE_PATH", "aurvyn_memory.db"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
