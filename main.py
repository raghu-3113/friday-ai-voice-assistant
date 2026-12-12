"""Run Friday in voice, keyboard or local browser mode."""

import argparse
import logging
import sys

from friday.config import AssistantError, Settings
from friday.conversation import Conversation, available_models, groq_completion
from friday.speak import speak
from friday.wake_word import Listener, after_wake, audio_installed


def voice_input(listener: Listener, wake: bool) -> str:
    if wake:
        print("Waiting for 'Friday' or 'Jarvis'…", flush=True)
        while True:
            command = after_wake(listener.listen())
            if command is not None:
                break
        if command:
            return command
    print("Listening…", flush=True)
    return listener.listen()


def conversation_loop(chat: Conversation, settings: Settings, args: argparse.Namespace) -> None:
    listener = None
    if not args.text:
        print("Voice input sends audio to Google, including while waiting for the wake word.")
        try:
            listener = Listener()
        except AssistantError as exc:
            logging.warning("%s Switching to keyboard.", exc)
    sound = bool(settings.voice_key and not args.mute and listener)
    print("FRIDAY  /  " + ("Voice" if listener else "Keyboard") +
          ("  /  Groq enabled" if chat.complete else "  /  Local commands"))
    print("Type or say 'help' for commands, 'goodbye' to exit.")
    if sound:
        print("Spoken replies send response text to Deepgram. Use --mute to disable.")
    while True:
        if listener:
            try:
                command = voice_input(listener, args.wake)
            except AssistantError as exc:
                logging.warning("%s Switching to keyboard.", exc)
                listener, sound = None, False
                continue
            if not command:
                print("No clear speech detected. Try again.")
                continue
        else:
            command = input("You  › ")
        try:
            reply = chat.ask(command)
        except AssistantError as exc:
            logging.warning("%s", exc)
            continue
        print(f"Friday  › {reply.text}", flush=True)
        if sound:
            try:
                speak(reply.text, settings.voice_key)
            except AssistantError as exc:
                logging.warning("%s Muting this session.", exc)
                sound = False
        if reply.end:
            return


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--text", action="store_true", help="type commands without audio")
    modes.add_argument("--wake", action="store_true", help="require Friday or Jarvis before each turn")
    modes.add_argument("--web", action="store_true", help="serve the local browser interface")
    modes.add_argument("--list-models", action="store_true", help="query Groq for model IDs without sending a prompt")
    modes.add_argument("--check", action="store_true", help="show configuration without contacting providers")
    parser.add_argument("--mute", action="store_true", help="disable spoken replies")
    args = parser.parse_args()
    logging.basicConfig(format="%(levelname)s  %(message)s", level=logging.WARNING)
    settings = Settings.load()
    if args.list_models:
        try:
            models = available_models(settings)
        except AssistantError as exc:
            logging.error("%s", exc)
            return 1
        print("Groq catalog (includes non-chat models, subject to project permissions):")
        for model in models:
            print(model, "(configured)" if model == settings.model else "")
        if settings.model not in models:
            print("Configured model missing. Update GROQ_MODEL in .env and restart Friday.")
            return 1
        return 0
    if args.check:
        print("Groq key:", "configured" if settings.groq_key else "absent")
        print("Deepgram key:", "configured" if settings.voice_key else "absent")
        print("Audio modules:", "installed" if audio_installed() else "absent")
        print("No credentials, hardware or network connections tested.")
        return 0
    chat = Conversation(groq_completion(settings) if settings.groq_key else None)
    try:
        if args.web:
            from friday.server import serve
            serve(chat, "" if args.mute else settings.voice_key)
        else:
            conversation_loop(chat, settings, args)
    except (KeyboardInterrupt, EOFError):
        print("\nSession closed.")
    except OSError:
        logging.error("Could not open local input or start the server. Check your terminal and port 8765.")
        return 1
    finally:
        chat.reset()
    return 0


if __name__ == "__main__":
    sys.exit(main())
