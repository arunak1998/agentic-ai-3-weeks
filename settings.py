"""Settings shared by all three weeks."""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()

ROOT = Path(__file__).parent
NOTES_DIR = Path(os.getenv("NOTES_DIR") or ROOT / "notes")
DATA_DIR = Path(os.getenv("DATA_DIR") or ROOT / "data")
MODEL = os.getenv("MODEL") or "google_genai:gemini-3.8-flash"

DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_model():
    return init_chat_model(MODEL)
