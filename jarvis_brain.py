"""Local intents and bounded, per-session context for Groq."""

import re
import unicodedata
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from config import AssistantError, Settings

MAX_INPUT = 1200
MAX_TURNS = 8
PROMPT = (
    "You are Friday, a professional voice assistant. Answer directly and politely "
    "in one or two short spoken sentences. Don't add greetings. You cannot "
    "execute actions, access the user's device, or retrieve live information."
)
HELP = (
    "Try 'My name is Sam', 'What is my name?', 'What time is it?', "
    "'Today's date', 'Reset memory' or 'Goodbye'. General questions use Groq."
)
EXIT = {"goodbye", "end chat", "stop friday", "stop jarvis", "exit", "quit"}
WORD = r"[^\W\d_]+(?:['’-][^\W\d_]+)*"
INTRO = re.compile(
    rf"(?:(?:hello|hey|hi)[, ]+)?(?:my name is|call me) "
    rf"(?P<name>{WORD}(?: {WORD}){{0,2}}?)"
    r"(?P<ask>[,.!? ]+(?:and )?(?:what is|what's) your name)?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Reply:
    text: str
    source: str = "local"
    clear: bool = False
    end: bool = False


def clean(text: str) -> str:
    """Normalize whitespace and strip terminal control characters."""
    return " ".join("".join(
        c for c in text if c.isspace() or unicodedata.category(c) not in {"Cc", "Cs", "Cf"}
    ).split())


def groq_completion(settings: Settings) -> Callable[[list[dict]], str]:
    """Reuse a single client. Only make requests for non-local questions."""
    from groq import APIConnectionError, APIError, APIStatusError, Groq

    client = Groq(api_key=settings.groq_key, timeout=15.0, max_retries=0)

    def complete(messages: list[dict]) -> str:
        try:
            result = client.chat.completions.create(
                model=settings.model, messages=messages, max_tokens=180, temperature=0.3
            )
        except APIConnectionError:
            raise AssistantError("Groq is unreachable. Check your connection and retry.") from None
        except APIStatusError as exc:
            reasons = {
                400: "Check GROQ_MODEL and the size of your question.",
                401: "Check GROQ_API_KEY and restart Friday.",
                403: "Check your Groq permissions.",
                404: "Check GROQ_MODEL and restart Friday.",
                429: "Groq rate limit reached. Try again later.",
            }
            raise AssistantError(reasons.get(exc.status_code, "Groq request failed. Retry later.")) from None
        except APIError:
            raise AssistantError("Groq could not process the request.") from None

        if not result.choices:
            raise AssistantError("Groq returned no answer. Try again.")
        return result.choices[0].message.content or ""

    return complete


class Conversation:
    def __init__(self, complete: Callable[[list[dict]], str] | None = None):
        self.complete = complete
        self.name: str | None = None
        self.history: deque[tuple[str, str]] = deque(maxlen=MAX_TURNS)

    def reset(self) -> None:
        self.name = None
        self.history.clear()

    def ask(self, text: str) -> Reply:
        if not isinstance(text, str) or len(text) > MAX_INPUT or not (question := clean(text)):
            raise AssistantError(f"Enter between 1 and {MAX_INPUT} characters.")
        phrase = question.rstrip("?!., ").replace("’", "'")
        command = phrase.casefold()
        if command in EXIT or command in {"reset memory", "clear memory", "forget me"}:
            self.reset()
            end = command in EXIT
            return Reply("Goodbye." if end else "Memory cleared.", clear=True, end=end)
        if command in {"help", "what can you do"}:
            return Reply(HELP)
        if command in {"what time is it", "what's the time", "time"}:
            return Reply(datetime.now().strftime("It's %I:%M %p."))
        if command in {"today's date", "what's today's date", "what is today's date", "date"}:
            return Reply(datetime.now().strftime("Today is %A, %B %d, %Y."))
        if command in {"what is my name", "what's my name", "do you remember my name"}:
            return Reply(f"Your name is {self.name}." if self.name else "You haven't told me your name yet.")
        if command in {"what is your name", "what's your name", "who are you"}:
            return Reply("I am Friday. How can I help you?")
        if re.fullmatch(r"(hi|hey|hello)(,? (friday|jarvis))?", command):
            return Reply(f"Hello{(' ' + self.name) if self.name else ''}. How can I help you?")
        if match := INTRO.fullmatch(phrase):
            name = match["name"]
            if len(name) > 60:
                raise AssistantError("Please use a shorter name.")
            self.name = name.title() if name.islower() else name
            greeting = "I am Friday." if match["ask"] else "How can I help you?"
            return Reply(f"Nice to meet you, {self.name}. {greeting}")

        if self.complete is None:
            raise AssistantError("Set GROQ_API_KEY and restart for AI answers. Try 'help' for local commands.")

        messages = [{"role": "system", "content": PROMPT}]
        for user, assistant in self.history:
            messages.extend([
                {"role": "user", "content": user},
                {"role": "assistant", "content": assistant},
            ])
        messages.append({"role": "user", "content": question})
        answer = clean(self.complete(messages))
        if not answer:
            raise AssistantError("Groq returned an empty answer. Try again.")
        # Commit complete pairs only. A failed request must never leak into a retry.
        self.history.append((question, answer))
        return Reply(answer, source="groq")
