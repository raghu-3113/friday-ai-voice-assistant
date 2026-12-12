"""Deepgram speech synthesis and optional in-memory desktop playback."""

import io
import wave

import requests

from friday.config import AssistantError

URL = "https://api.deepgram.com/v1/speak"


def synthesize(text: str, key: str) -> bytes:
    if not key:
        raise AssistantError("Set DEEPGRAM_API_KEY and restart for spoken replies.")
    if len(text) > 2000:
        raise AssistantError("Reply too long for speech. Read the transcript instead.")
    try:
        response = requests.post(
            URL,
            params={"model": "aura-asteria-en", "encoding": "linear16", "container": "wav"},
            headers={"Authorization": f"Token {key}"},
            json={"text": text},
            timeout=(4, 20),
            allow_redirects=False,
        )
        if response.status_code in (401, 403):
            raise AssistantError("Check DEEPGRAM_API_KEY and restart for spoken replies.")
        if response.status_code == 429:
            raise AssistantError("Deepgram rate limit reached. Try again later.")
        if response.status_code != 200:
            raise AssistantError("Speech generation failed. Read the transcript instead.")
        data = response.content
    except requests.RequestException:
        raise AssistantError("Deepgram unavailable. Read the transcript instead.") from None
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE" or len(data) <= 44:
        raise AssistantError("Deepgram returned invalid audio.")
    return data


def speak(text: str, key: str) -> None:
    data = synthesize(text, key)
    try:
        import pyaudio

        with wave.open(io.BytesIO(data), "rb") as audio:
            player = pyaudio.PyAudio()
            try:
                stream = player.open(
                    format=player.get_format_from_width(audio.getsampwidth()),
                    channels=audio.getnchannels(), rate=audio.getframerate(), output=True,
                )
                try:
                    while chunk := audio.readframes(2048):
                        stream.write(chunk)
                finally:
                    stream.close()
            finally:
                player.terminate()
    except (ImportError, OSError, ValueError, EOFError, wave.Error):
        raise AssistantError("Playback failed. Check your output device or use --mute.") from None
