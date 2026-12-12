# Friday AI Voice Assistant

Friday is a personal assistant for a single computer. Speak a question, edit a dictated message in the browser, or use the terminal. Friday handles a small set of commands locally so you can demonstrate the conversation flow without an account, audio hardware or API credits.

![Friday in Chromium showing the local commands, voice controls and message field](docs/images/welcome.png)

[Name recall in a conversation](docs/images/conversation.png) · [Mobile dark theme](docs/images/mobile-dark.png) · [Engineering notes](docs/engineering.md)

## Try it without credentials

Use Python 3.11 or 3.12. From the repository directory, create an isolated environment.

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell users can activate with .\.venv\Scripts\Activate.ps1 instead
python -m pip install -r requirements-core.txt
python main.py --web
```

Open **http://127.0.0.1:8765** on the same computer. Try these in sequence.

| Enter | Expected behavior |
| --- | --- |
| My name is Sam | Friday learns a name for this session. |
| What's my name? | Friday recalls Sam without calling a model. |
| What time is it? | Friday reads the computer's local clock. |
| Reset memory | Friday clears the name, AI context and visible web conversation. |
| What's my name? | Friday asks for an introduction again. |

Use **Ctrl+C** in the terminal to stop the server. Restart with `python main.py --text` for a keyboard-only console.

## Voice and AI setup

For desktop microphone input and speaker playback, install the full dependencies. On Debian or Ubuntu, install `portaudio19-dev` and the Python development headers first. On macOS use `brew install portaudio`. On Windows, use 64-bit Python 3.12 for microphone support. [PyAudio 0.2.14](https://pypi.org/project/PyAudio/0.2.14/#files) has a Windows wheel for Python 3.12 and none for 3.14. If pip asks for Microsoft Visual C++, avoid compiling by using a dedicated environment from PowerShell.

```powershell
# If Python 3.12 is missing, install it with winget install -e --id Python.Python.3.12
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install --only-binary=PyAudio -r requirements.txt
.\.venv312\Scripts\python.exe main.py --check
.\.venv312\Scripts\python.exe main.py --web
```

Use that same interpreter for all commands below. For other systems, install in your activated environment.

```bash
python -m pip install -r requirements.txt
python -m pip check
python main.py --check
```

To enable remote answers or spoken replies, copy [.env.example](.env.example) to `.env` beside `main.py` and set only the keys you need. An existing environment variable takes precedence. Restart Friday after editing. Keep credentials out of commits, logs and screenshots.

| Setting | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Enable general questions using Groq chat completions. |
| `GROQ_MODEL` | Defaults to `openai/gpt-oss-20b`. Choose an available chat model on your account if needed. |
| `DEEPGRAM_API_KEY` | Enable Deepgram Aura speech output. Unset it or use `--mute` for text replies. |

**Upgrading an existing installation** · Groq [retired Llama 3.1 8B Instant for free and developer accounts](https://console.groq.com/docs/deprecations). Update the old line in your existing `.env` to `GROQ_MODEL=openai/gpt-oss-20b`. Check for a conflicting system variable, then restart Friday. Run `python main.py --list-models` to request the Groq catalog without sending a prompt. The catalog includes non-chat models and cannot guarantee project permissions. Friday keeps explicit model choices and never silently resends a prompt to another model.

The providers may have quotas or usage charges. `--check` checks whether keys and audio modules are present. It does not validate credentials, device access or provider availability.

| Command | Input and output |
| --- | --- |
| `python main.py` | Microphone conversation. Spoken replies when Deepgram is configured. Falls back to typing on input errors. |
| `python main.py --wake` | Begin each turn with “Friday” or “Jarvis”. Say “Friday, what time is it?” or pause after the name. |
| `python main.py --mute` | Use the microphone and read replies in the terminal. |
| `python main.py --web` | Type or click the microphone, review the words and send. Playback starts off. Enable it with the voice control. |
| `python main.py --text` | Keyboard and text only. General questions still use Groq if configured. |

Say or type **help** for examples. **Goodbye**, **end chat**, **stop Friday** and **stop Jarvis** clear memory and exit the CLI. In the browser they clear the conversation and leave the server ready for a new session.

## How a turn works

```mermaid
flowchart LR
    Mic[Computer microphone] --> SR[SpeechRecognition / Google]
    SR -->|Transcript| Input[CLI or browser]
    Input -->|Text| Router{Local command?}
    Router -->|Yes| Local[Name, clock, help or reset]
    Router -->|No, key set| Model[Groq with bounded history]
    Router -->|No key| Setup[Setup guidance]
    Local --> Text[Reply]
    Model --> Text
    Text --> Input
    Text -->|Speech enabled| TTS[Deepgram WAV]
    TTS --> Audio[PyAudio or browser playback]
```

The Python session matches complete commands before sending other questions to the model. Explicit introductions such as “Call me Sam” set the name. Ambiguous statements such as “I'm tired” are treated as general prompts. Only successful AI turns enter the eight-pair context window. The local name is separate and is never inserted into the system prompt. The model generates short answers with temperature 0.3 and a 768-token completion budget for GPT-OSS (including reasoning), or 180 tokens for other models. There is no training dataset or locally trained model.

## Privacy and deployment limits

- **Voice input is online.** SpeechRecognition sends clips to Google for English transcription, including phrases heard while waiting for a wake word. Wake matching happens after transcription. Use typed local commands for a provider-free demo.
- **Groq** receives the current general question and up to eight earlier successful AI exchanges. **Deepgram** receives reply text, which can include your name. Reset cannot delete information already sent to providers.
- Friday keeps context in process memory and audio in memory. The browser shows up to 20 exchanges. Reloading hides the transcript but keeps server memory. Terminal scrollback can retain text.
- This is a **local, single-user application**. All tabs share one server session. The microphone belongs to the machine running Python. Use one tab and reset between users. Keep the server on loopback. It has no user authentication or tenant isolation.
- Generated answers can be wrong. Friday has no live search, device control or access to calendars. Verify important answers independently.

## Project layout

| Path | Responsibility |
| --- | --- |
| [main.py](main.py), [config.py](config.py) | Startup, configuration, CLI controls and fallback behavior |
| [jarvis_brain.py](jarvis_brain.py) | Local intent handling, session state and Groq requests |
| [wake_word.py](wake_word.py), [speak.py](speak.py) | Microphone capture, wake matching, speech synthesis and playback |
| [server.py](server.py), [web/](web/) | Loopback HTTP endpoints and accessible HTML, CSS and JavaScript controls |
| [tests/](tests/), [scripts/](scripts/), [CI](.github/workflows/test.yml) | Offline tests, Chromium checks and screenshot capture |

## Verification

Install the full dependencies before running the Python suite.

```bash
python -m unittest discover -s tests -v
python -m pip install "playwright>=1.50,<2"
python -m playwright install chromium
python scripts/check_browser.py
```

The test suite uses simulated providers and exercises real loopback HTTP requests. The browser check uses a fresh credential-free session, checks name recall, reset and error recovery, and saves desktop and mobile PNGs in `artifacts/`. CI runs the Python suite on 3.11 and 3.12 and uploads screenshots for seven days. See the [engineering notes](docs/engineering.md) for the manual audio checklist, tradeoffs and interview guide.

## Next steps

Evaluate offline wake detection to avoid sending background speech to a recognizer. Test microphone behavior across operating systems before adding other languages. Measure speech accuracy with consented recordings and separate capture, inference and playback latency.

Maintained by [raghu-3113](https://github.com/raghu-3113). No license file is included.
