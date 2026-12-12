"""Use temporary settings to keep the developer's own .env out of tests."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dotenv import dotenv_values

from friday.config import DEFAULT_MODEL, Settings


class SetupTests(unittest.TestCase):
    def test_public_template_has_empty_keys(self):
        template = Path(__file__).resolve().parents[1] / ".env.example"
        values = dotenv_values(template, interpolate=False)
        for key in ("GROQ_API_KEY", "DEEPGRAM_API_KEY"):
            self.assertTrue(values.get(key) == "", f"Leave {key} empty in .env.example")
        self.assertEqual(values["GROQ_MODEL"], DEFAULT_MODEL)

    @patch.dict(os.environ, {}, clear=True)
    def test_loads_both_keys_beside_main(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".env").write_text(
                "GROQ_API_KEY=example-chat\nDEEPGRAM_API_KEY=example-audio\n",
                encoding="utf-8",
            )
            with patch("friday.config.__file__", str(root / "friday" / "config.py")):
                settings = Settings.load()
                self.assertEqual(settings.groq_key, "example-chat")
                self.assertEqual(settings.voice_key, "example-audio")
                os.environ["GROQ_API_KEY"] = "environment-override"
                self.assertEqual(Settings.load().groq_key, "environment-override")
