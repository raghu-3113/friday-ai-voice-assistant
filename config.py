"""Load optional credentials only at startup, never in client code."""

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_MODEL = "llama-3.1-8b-instant"


@dataclass(frozen=True)
class Settings:
    groq_key: str = field(default="", repr=False)
    voice_key: str = field(default="", repr=False)
    model: str = DEFAULT_MODEL

    @classmethod
    def load(cls) -> "Settings":
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).with_name(".env"), interpolate=False)

        def key(name: str) -> str:
            value = os.getenv(name, "").strip()
            return "" if value == "your_api_key_here" else value

        return cls(
            groq_key=key("GROQ_API_KEY"),
            voice_key=key("DEEPGRAM_API_KEY"),
            model=os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL,
        )


class AssistantError(Exception):
    """A message safe to display without provider response bodies or keys."""
