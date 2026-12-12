import json
import unittest
from http.client import HTTPConnection
from threading import Thread
from unittest.mock import Mock, patch

from friday.conversation import Conversation
from friday.server import FridayServer


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = FridayServer(Conversation(), "private-example", port=0)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.server.chat.reset()
        self.server.last_reply = ""

    def request(self, path, body=None, **headers):
        client = HTTPConnection(self.server.host, timeout=3)
        try:
            headers = {"Origin": "http://" + self.server.host, "Content-Type": "application/json", **headers}
            client.request("GET" if body is None else "POST", path, body, headers)
            response = client.getresponse()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, response.read()
        finally:
            client.close()

    def test_assets_only(self):
        for path in ("/", "/app.js", "/style.css"):
            self.assertEqual(self.request(path)[0], 200)
        for path in ("/.env", "/../config.py", "/api/listen"):
            self.assertEqual(self.request(path)[0], 404)

    def test_cross_origin_and_host(self):
        for headers in ({"Origin": "https://example.org"}, {"Host": "example.org"},
                        {"Content-Type": "text/plain"}):
            self.assertEqual(self.request("/api/listen", "{}", **headers)[0], 403)

    def test_bad_data(self):
        for body in ("[0]", "not-json", "x" * 16385):
            self.assertEqual(self.request("/api/ask", body)[0], 400)
        self.assertEqual(self.request("/api/ask", '{"text": 0}')[0], 422)

    def test_capabilities_contain_no_key(self):
        status, data = self.request("/api/status", "{}")
        self.assertEqual(status, 200)
        self.assertNotIn(b"private-example", data)
        self.assertTrue(json.loads(data)["speech"])

    def test_dictation_waits_for_review(self):
        with patch.object(self.server, "listener", Mock(listen=Mock(return_value="Call me Sam"))):
            self.assertEqual(json.loads(self.request("/api/listen", "{}")[1])["text"], "Call me Sam")
            self.assertIsNone(self.server.chat.name)

    @patch("friday.server.synthesize", return_value=b"audio")
    def test_speech_only_for_last_reply(self, synthesize):
        self.request("/api/ask", '{"text":"hello"}')
        self.assertEqual(self.request("/api/speech", "{}"), (200, b"audio"))
        self.assertEqual(self.request("/api/speech", "{}")[0], 422)
        self.request("/api/ask", '{"text":"reset memory"}')
        self.assertEqual(self.request("/api/speech", "{}")[0], 422)
        synthesize.assert_called_once()

    def test_busy(self):
        with self.server.lock:
            self.assertEqual(self.request("/api/ask", "{}")[0], 409)
