"""One microphone and one recognizer for both activation and dictation."""

import re
from importlib.util import find_spec

from friday.config import AssistantError

# The library's legacy recognizer defaults to an unencrypted URL.
GOOGLE_ENDPOINT = "https://www.google.com/speech-api/v2/recognize"
WAKE = re.compile(r"^(?:hey[ ,]+)?(?:friday|jarvis)\b[\s,.:!?-]*", re.I)


def after_wake(text: str) -> str | None:
    """None means no activation. An empty string means wait for a command."""
    match = WAKE.match(text.strip())
    return text.strip()[match.end():] if match else None


def audio_installed() -> bool:
    return all(find_spec(name) is not None for name in ("speech_recognition", "pyaudio"))


class Listener:
    def __init__(self):
        try:
            import speech_recognition as sr
            self.recognizer = sr.Recognizer()
            self.recognizer.operation_timeout = 10
            self.microphone = sr.Microphone()
        except (ImportError, AttributeError, OSError, AssertionError):
            raise AssistantError(
                "Microphone unavailable. Check PyAudio, audio input and permissions or use --text."
            ) from None
        self.calibrated = False

    def listen(self) -> str:
        import speech_recognition as sr

        try:
            with self.microphone as source:
                if not self.calibrated:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    self.calibrated = True
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=15)
            return self.recognizer.recognize_google(
                audio, language="en-US", endpoint=GOOGLE_ENDPOINT
            ).strip()
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return ""
        except (sr.RequestError, TimeoutError, ValueError, LookupError):
            raise AssistantError("Speech recognition failed. Check your network or type instead.") from None
        except (AttributeError, OSError, AssertionError):
            raise AssistantError("Audio input failed. Check your microphone or type instead.") from None
