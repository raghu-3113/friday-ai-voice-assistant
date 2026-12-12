"""Single-user loopback UI. Only explicit same-origin POSTs can use providers."""

import json
import logging
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from friday.config import AssistantError
from friday.conversation import Conversation, clean
from friday.speak import synthesize
from friday.wake_word import Listener, audio_installed

WEB = Path(__file__).resolve().parents[1] / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


class FridayServer(ThreadingHTTPServer):
    def __init__(self, chat: Conversation, voice_key: str, port: int = 8765):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.chat = chat
        self.voice_key = voice_key
        self.listener = None
        self.lock = Lock()
        self.last_reply = ""

    def command(self, path: str, data: dict) -> dict | bytes:
        if path == "/api/status":
            return {"ai": bool(self.chat.complete), "speech": bool(self.voice_key),
                    "mic": audio_installed()}
        if path == "/api/listen":
            if self.listener is None:
                self.listener = Listener()
            transcript = clean(self.listener.listen())
            if not transcript:
                raise AssistantError("No clear speech detected. Try again or type a message.")
            return {"text": transcript}
        if path == "/api/ask":
            reply = self.chat.ask(data.get("text"))
            self.last_reply = "" if reply.clear else reply.text
            return asdict(reply)
        if path == "/api/speech" and self.last_reply:
            text, self.last_reply = self.last_reply, ""
            return synthesize(text, self.voice_key)
        raise AssistantError("No such action available.")


class Handler(BaseHTTPRequestHandler):
    server: FridayServer
    timeout = 10

    def log_message(self, format, *args):
        # Request paths can contain personal information.
        pass

    def respond(self, status: int, value: dict | bytes, mime="application/json") -> None:
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; media-src blob:; object-src 'none'; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.headers.get("Host") != self.server.host or self.path not in ASSETS:
            self.respond(404, {})
            return
        filename, mime = ASSETS[self.path]
        self.respond(200, (WEB / filename).read_bytes(), mime)

    def do_POST(self) -> None:
        if (self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != f"http://{self.server.host}"
                or self.headers.get_content_type() != "application/json"):
            self.respond(403, {"error": "Open the local address shown in your terminal."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384 or self.headers.get("Transfer-Encoding"):
                raise ValueError
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, RecursionError, TimeoutError):
            self.respond(400, {"error": "Invalid request."})
            return
        if not self.server.lock.acquire(blocking=False):
            self.respond(409, {"error": "Friday is busy. Finish the current request first."})
            return
        try:
            result = self.server.command(self.path, data)
        except AssistantError as exc:
            self.respond(422, {"error": str(exc)})
            return
        except Exception as exc:
            logging.error("Local request failed (%s)", type(exc).__name__)
            self.respond(500, {"error": "Unexpected error. Restart Friday and try again."})
            return
        finally:
            self.server.lock.release()
        self.respond(200, result, "audio/wav" if isinstance(result, bytes) else "application/json")


def serve(chat: Conversation, voice_key: str) -> None:
    with FridayServer(chat, voice_key) as server:
        print(f"Open http://{server.host} in one tab. Press Ctrl+C here to stop.", flush=True)
        server.serve_forever()
