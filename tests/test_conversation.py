import unittest
from unittest.mock import Mock, patch

from friday.config import AssistantError, Settings
from friday.conversation import MAX_INPUT, MAX_TURNS, PROMPT, Conversation
from main import main, voice_input
from friday.wake_word import after_wake


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.complete = Mock(return_value="An answer.")
        self.chat = Conversation(self.complete)

    def test_local_intents_use_no_provider(self):
        for prompt in ("Hi!", "What time is it?", "What's today's date?", "Help", "Who are you?"):
            self.assertEqual(self.chat.ask(prompt).source, "local")
        self.complete.assert_not_called()

    def test_introduction_and_recall(self):
        reply = self.chat.ask("Hi, my name is Sam, what's your name?")
        self.assertIn("I am Friday", reply.text)
        self.assertEqual(self.chat.ask("What's my name?").text, "Your name is Sam.")
        self.chat.ask("Call me Ana-María")
        self.assertEqual(self.chat.name, "Ana-María")
        self.complete.assert_not_called()

    def test_intent_collisions(self):
        for prompt in ("I'm tired", "I am hungry", "Explain goodbye in French", "Hi, explain TCP"):
            self.assertEqual(self.chat.ask(prompt).source, "groq")
        self.assertIsNone(self.chat.name)
        self.assertEqual(self.complete.call_count, 4)

    def test_session_isolation(self):
        self.chat.ask("My name is Lee")
        self.assertIsNone(Conversation().name)
        self.chat.ask("Explain TCP")
        self.assertNotIn("Lee", str(self.complete.call_args))

    def test_clear_keeps_system_prompt(self):
        self.chat.ask("Call me Sam")
        self.chat.ask("Tell a joke")
        reply = self.chat.ask("Reset memory.")
        self.assertTrue(reply.clear)
        self.assertFalse(reply.end)
        self.assertIsNone(self.chat.name)
        self.chat.ask("Another joke")
        self.assertEqual(self.complete.call_args.args[0], [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": "Another joke"},
        ])

    def test_exit_aliases(self):
        for prompt in ("goodbye", "stop Jarvis", "Stop Friday!", "end chat"):
            self.chat.ask("Call me Lee")
            self.assertTrue(self.chat.ask(prompt).end)
            self.assertIsNone(self.chat.name)

    def test_no_credentials(self):
        with self.assertRaisesRegex(AssistantError, "GROQ_API_KEY"):
            Conversation().ask("What is gravity?")

    def test_invalid_input(self):
        for value in ("", "  ", None, 3, [], "x" * (MAX_INPUT + 1), "\x00"):
            with self.subTest(value=value), self.assertRaises(AssistantError):
                self.chat.ask(value)
        self.complete.assert_not_called()

    def test_bounded_history_preserves_case_and_order(self):
        for i in range(MAX_TURNS + 2):
            self.chat.ask(f"Question {i}")
        self.assertEqual(len(self.chat.history), MAX_TURNS)
        self.assertEqual(self.chat.history[0], ("Question 2", "An answer."))
        messages = self.complete.call_args.args[0]
        self.assertEqual(len(messages), 2 * MAX_TURNS + 2)
        self.assertEqual(messages[1]["content"], "Question 1")
        self.assertEqual(messages[2]["role"], "assistant")

    def test_failure_does_not_change_context(self):
        self.complete.side_effect = ["OK", AssistantError("offline"), "  "]
        self.chat.ask("First")
        for question in ("Second", "Third"):
            with self.assertRaises(AssistantError):
                self.chat.ask(question)
        self.assertEqual(list(self.chat.history), [("First", "OK")])

    def test_wake_word_boundaries(self):
        self.assertIsNone(after_wake("It is Friday"))
        self.assertIsNone(after_wake("Fridays"))
        self.assertEqual(after_wake("Hey Friday, Tell me more"), "Tell me more")
        self.assertEqual(after_wake("Jarvis!"), "")

    def test_wake_standalone_and_inline(self):
        listener = Mock()
        listener.listen.side_effect = ["Ignore this", "Jarvis", "Hello", "Friday time"]
        self.assertEqual(voice_input(listener, True), "Hello")
        self.assertEqual(voice_input(listener, True), "time")

    @patch("main.Settings.load", return_value=Settings())
    @patch("main.Listener", side_effect=AssistantError("No mic"))
    @patch("builtins.input", side_effect=["hello", "goodbye"])
    @patch("sys.argv", ["main.py"])
    def test_missing_microphone_falls_back(self, keyboard, listener, settings):
        self.assertEqual(main(), 0)
        self.assertEqual(keyboard.call_count, 2)


if __name__ == "__main__":
    unittest.main()
