import io
import os
import unittest
import wave
from unittest.mock import MagicMock, Mock, patch

import httpx
import requests
from groq import APIStatusError

from friday.config import AssistantError, Settings
from friday.conversation import available_models, groq_completion
from friday.speak import speak, synthesize


def wav_bytes():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setparams((1, 2, 16000, 0, "NONE", ""))
        writer.writeframes(bytes(32))
    return buffer.getvalue()


class ServiceTests(unittest.TestCase):
    @patch.dict(os.environ, {"GROQ_API_KEY": "private-example", "DEEPGRAM_API_KEY": "your_api_key_here"})
    @patch("dotenv.load_dotenv")
    def test_config_redacts_secrets(self, load):
        settings = Settings.load()
        self.assertNotIn("private-example", repr(settings))
        self.assertEqual(settings.voice_key, "")

    @patch("groq.Groq")
    def test_default_uses_gpt_oss_voice_settings(self, client):
        create = client.return_value.chat.completions.create
        create.return_value.choices = [Mock(message=Mock(content="Answer"))]
        self.assertEqual(groq_completion(Settings())([]), "Answer")
        self.assertEqual(create.call_args.kwargs["model"], "openai/gpt-oss-20b")
        self.assertEqual(create.call_args.kwargs["reasoning_effort"], "low")
        self.assertFalse(create.call_args.kwargs["include_reasoning"])

    @patch("groq.Groq")
    def test_model_lookup_does_not_generate_an_answer(self, client):
        api = client.return_value.__enter__.return_value
        api.models.list.return_value.data = [Mock(id="z"), Mock(id="a")]
        self.assertEqual(available_models(Settings(groq_key="example")), ["a", "z"])
        api.chat.completions.create.assert_not_called()
        with self.assertRaisesRegex(AssistantError, "GROQ_API_KEY"):
            available_models(Settings())

    @patch("groq.Groq")
    def test_retired_model_gives_migration_steps_without_retry(self, client):
        create = client.return_value.chat.completions.create
        for status in (400, 404):
            response = httpx.Response(status, request=httpx.Request("POST", "https://example.org"))
            create.side_effect = APIStatusError(
                "private", response=response, body={"code": "model_decommissioned"} if status == 400 else None
            )
            with self.assertRaisesRegex(AssistantError, "GROQ_MODEL=openai/gpt-oss-20b") as caught:
                groq_completion(Settings(model="llama-3.1-8b-instant"))([])
            self.assertNotIn("private", str(caught.exception))
        self.assertEqual(create.call_count, 2)

    @patch("groq.Groq")
    def test_model_choice_and_timeout(self, client):
        create = client.return_value.chat.completions.create
        create.return_value.choices = [Mock(message=Mock(content="Hello"))]
        complete = groq_completion(Settings(model="example-model"))
        self.assertEqual(complete([]), "Hello")
        self.assertEqual(create.call_args.kwargs["model"], "example-model")
        self.assertNotIn("reasoning_effort", create.call_args.kwargs)
        self.assertEqual(client.call_args.kwargs["timeout"], 15.0)
        create.return_value.choices = []
        with self.assertRaises(AssistantError):
            complete([])

    @patch("groq.Groq")
    def test_rate_limit_redacts_response(self, client):
        response = httpx.Response(429, request=httpx.Request("POST", "https://example.org"))
        client.return_value.chat.completions.create.side_effect = APIStatusError(
            "private", response=response, body=None
        )
        with self.assertRaisesRegex(AssistantError, "rate limit") as caught:
            groq_completion(Settings())([])
        self.assertNotIn("private", str(caught.exception))

    @patch("friday.speak.requests.post")
    def test_voice_errors(self, post):
        with self.assertRaises(AssistantError):
            synthesize("Hello", "")
        post.assert_not_called()
        for status in (200, 401, 429, 500):
            post.return_value = Mock(status_code=status, content=b"private")
            with self.assertRaises(AssistantError) as caught:
                synthesize("Hello", "example")
            self.assertNotIn("private", str(caught.exception))
        post.side_effect = requests.Timeout("private")
        with self.assertRaises(AssistantError):
            synthesize("Hello", "example")
        self.assertEqual(post.call_args.kwargs["timeout"], (4, 20))
        self.assertFalse(post.call_args.kwargs["allow_redirects"])

    @patch("friday.speak.requests.post")
    def test_cleanup_after_playback_failure(self, post):
        post.return_value = Mock(status_code=200, content=wav_bytes())
        audio = MagicMock()
        player = audio.PyAudio.return_value
        stream = player.open.return_value
        stream.write.side_effect = OSError("device disconnected")
        with patch.dict("sys.modules", {"pyaudio": audio}), self.assertRaises(AssistantError):
            speak("Hello", "example")
        stream.close.assert_called_once()
        player.terminate.assert_called_once()


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        import speech_recognition as sr
        from friday.wake_word import Listener

        self.sr = sr
        with patch.object(sr, "Microphone"), patch.object(sr, "Recognizer", autospec=True):
            self.listener = Listener()
        self.recognizer = self.listener.recognizer

    def test_encrypted_endpoint_and_calibration(self):
        self.recognizer.recognize_google.return_value = " Hello "
        for _ in range(2):
            self.assertEqual(self.listener.listen(), "Hello")
        self.recognizer.adjust_for_ambient_noise.assert_called_once()
        self.assertEqual(self.recognizer.listen.call_args.kwargs, {"timeout": 5, "phrase_time_limit": 15})
        self.assertEqual(self.recognizer.operation_timeout, 10)
        self.assertTrue(self.recognizer.recognize_google.call_args.kwargs["endpoint"].startswith("https://"))

    def test_silence_and_unclear_audio(self):
        self.recognizer.listen.side_effect = self.sr.WaitTimeoutError()
        self.assertEqual(self.listener.listen(), "")
        self.recognizer.recognize_google.assert_not_called()
        self.recognizer.listen.side_effect = None
        self.recognizer.recognize_google.side_effect = self.sr.UnknownValueError()
        self.assertEqual(self.listener.listen(), "")

    def test_recognition_errors_hide_details(self):
        self.recognizer.recognize_google.side_effect = self.sr.RequestError("private")
        with self.assertRaises(AssistantError) as caught:
            self.listener.listen()
        self.assertNotIn("private", str(caught.exception))
