# Friday AI Voice Assistant

Friday is a Python assistant you can talk to from a terminal or a local browser. You can edit a dictated question before sending it, ask follow-up questions and listen to the answer. Try local commands without an account, then add your own keys for AI answers and speech.

[Install](#installation) · [Set up keys](#api-keys) · [Run Friday](#run-friday) · [Project files](#project-files) · [Tests](#tests)

![Friday in a desktop browser with voice controls, command shortcuts and a message field](docs/images/welcome.png)

[Conversation example](docs/images/conversation.png) · [Mobile layout in dark mode](docs/images/mobile-dark.png) · [Engineering notes](docs/engineering.md)

## Progress since the first version

The [original roadmap](https://github.com/raghu-3113/friday-ai-voice-assistant/blob/cbb697060d235a3ef6fe06814d8d0415d87a3f34/README.md#future-improvements) listed four goals. Here is what you can try today.

| Goal | Status | How to try it |
| --- | --- | --- |
| Graphical interface | Implemented | Run `python main.py --web` for editable dictation, keyboard input and optional playback. The interface follows your system theme. |
| Better wake word detection | Improved | Run `python main.py --wake`. Say “Friday, what time is it?” or say “Jarvis” and pause. “It is Friday” won't activate it. Recognition still uses Google. |
| Conversation memory | Improved | Introduce yourself, ask Friday to recall your name, then reset. The session also keeps up to eight successful AI exchanges for follow-ups. Memory clears on shutdown. |
| Multiple languages | Planned | Speech recognition currently uses US English. |

## Installation

### 1. Get the code

Install [Git](https://git-scm.com/downloads) and [Python](https://www.python.org/downloads/). Python 3.12 is recommended. Python 3.11 is also tested on Linux.

```sh
git clone https://github.com/raghu-3113/friday-ai-voice-assistant.git
cd friday-ai-voice-assistant
```

Already have the project? Open a terminal in the folder containing `main.py`. Keep your existing `.env` file.

### 2. Create a virtual environment

Choose the commands for your terminal. Keep that terminal open for the remaining steps.

**Windows Command Prompt (CMD)**

```bat
py -3.12 -m venv .venv312
.venv312\Scripts\activate.bat
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
```

Use 64-bit Python 3.12 on Windows. If it is missing, run `winget install -e --id Python.Python.3.12` and reopen the terminal. If PowerShell blocks activation, use CMD or replace `python` below with `.\.venv312\Scripts\python.exe`.

**macOS or Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

Check the active interpreter with `python -c "import sys; print(sys.executable)"`. Its path should include the environment you just created.

### 3. Install dependencies

For **keyboard input and browser playback**, start with the smaller install. You can add microphone support later.

```sh
python -m pip install -r requirements-core.txt
```

For **microphone input and desktop audio**, install the full requirements instead. They include the core packages.

| System | Audio setup |
| --- | --- |
| Windows | Run `python -m pip install --only-binary=PyAudio -r requirements.txt`. [PyAudio 0.2.14](https://pypi.org/project/PyAudio/0.2.14/#files) provides a Windows wheel for Python 3.12. |
| macOS | Run `brew install portaudio`, then `python -m pip install -r requirements.txt`. |
| Debian or Ubuntu | Run `sudo apt install portaudio19-dev python3-dev build-essential`, then `python -m pip install -r requirements.txt`. Use development headers matching your Python version. |

### 4. Check the installation

```sh
python -m pip check
python main.py --check
```

Missing keys are expected on a fresh installation. The core install can show “Audio modules: absent”. This check reports configuration only. It does not use API credits or test hardware.

## API keys

**Each person runs their own copy.** Skip this section to try [local commands](#run-friday). You can add either provider independently.

1. Create a key in the [Groq console](https://console.groq.com/keys) for general AI questions. For spoken replies, create a project key with speech synthesis access in the [Deepgram console](https://console.deepgram.com/).
2. Copy [`.env.example`](.env.example) to a file named `.env` next to `main.py`. If you already have one, edit it in place.

   | Terminal | Create the file only if missing |
   | --- | --- |
   | Windows CMD | `if not exist .env copy .env.example .env` |
   | PowerShell | `if (!(Test-Path .env)) { Copy-Item .env.example .env }` |
   | macOS or Linux | `cp -n .env.example .env` |

3. Open `.env` in a text editor. Paste your own keys after the equals signs. Leave unused keys blank.

   ```dotenv
   GROQ_API_KEY=
   GROQ_MODEL=openai/gpt-oss-20b
   DEEPGRAM_API_KEY=
   ```

4. Save the file and restart Friday. Existing environment variables take precedence. To check the Groq catalog without sending a prompt, run `python main.py --list-models`. Choose a chat model your project can access.

Keep `.env` private. Git ignores it. Only the blank template belongs in the repository. Never put a key in browser code, a screenshot or an issue. Each provider applies its own quotas and charges to the account behind the key.

## Run Friday

### 1. Start the app

```sh
python main.py --web
```

Open **http://127.0.0.1:8765** on the same computer. Leave the terminal running.

### 2. Try a conversation

| Try this | What to expect |
| --- | --- |
| Type “My name is Sam”, then “What's my name?” | Friday recalls Sam locally. Click **Reset** and ask again to confirm it forgot. |
| With Groq configured, ask “Why is the sky blue?” | Look for **Friday · Groq** above the answer. A general question tests the AI connection. |
| With Deepgram configured, click **Reset**, enable **Voice** and choose **Local time**. | Friday reads the time aloud. This tests speech without a Groq request. |
| With the full install, click the microphone beside an empty input and say “What time is it?” | Review the transcript before clicking Send. |

### 3. Stop or switch modes

Press **Ctrl+C** in the terminal to stop the browser server. To start again later, open the project folder, repeat the activation command in step 2 and run the command for your preferred mode.

| Command | Mode |
| --- | --- |
| `python main.py --text` | Keyboard conversation in the terminal |
| `python main.py` | Microphone conversation with automatic playback when Deepgram is configured |
| `python main.py --mute` | Microphone input with text replies |
| `python main.py --wake` | Say “Friday” or “Jarvis” before each turn |

Type or say **help** for examples. **Goodbye** clears memory and exits the CLI. In the browser it clears the conversation and keeps the server running.

## Troubleshooting

- **PyAudio won't install on Windows.** Check `python --version`. If it shows 3.14, activate the 3.12 environment in the correct shell. You can also invoke `.\.venv312\Scripts\python.exe` directly.
- **Groq can't access the model.** Groq [retired Llama 3.1 8B Instant for free and developer accounts](https://console.groq.com/docs/deprecations). Update old copies of `.env` to `GROQ_MODEL=openai/gpt-oss-20b`, check project permissions and restart.
- **No voice input or output.** Run `python main.py --check` in the same terminal. Check microphone permissions for Python, the default audio devices and the browser's playback permissions. The microphone button is disabled while a draft is present.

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

## Project files

| Path | What's inside |
| --- | --- |
| [main.py](main.py) | Start here for all run modes. |
| [friday/](friday/) | [Conversation and AI](friday/conversation.py), [microphone and wake words](friday/wake_word.py), [speech output](friday/speak.py), [local server](friday/server.py) and [configuration](friday/config.py). |
| [web/](web/) | HTML, CSS and JavaScript for the browser interface. |
| [tests/](tests/) | Python tests and a Chromium walkthrough. |
| [docs/](docs/) | Screenshots, design decisions and a demo guide. |
| [Core dependencies](requirements-core.txt) and [full dependencies](requirements.txt) | Install with or without desktop audio. |
| [GitHub Actions](.github/workflows/test.yml) | Automated checks for Linux, Windows and Chromium. |

## Tests

Install the full dependencies before running the Python suite.

```bash
python -m unittest discover -s tests -v
python -m pip install "playwright>=1.50,<2"
python -m playwright install chromium
python tests/check_browser.py
```

The test suite uses simulated providers and exercises real loopback HTTP requests. The browser check uses a fresh credential-free session, checks name recall, reset and error recovery, and saves desktop and mobile PNGs in `artifacts/`. CI runs the Python suite on Linux (3.11 and 3.12) and Windows (3.12) and uploads screenshots for seven days. See the [engineering notes](docs/engineering.md) for the manual audio checklist, tradeoffs and interview guide.

## Next steps

Evaluate offline wake detection to avoid sending background speech to a recognizer. Test microphone behavior across operating systems before adding other languages. Measure speech accuracy with consented recordings and separate capture, inference and playback latency.

Maintained by [raghu-3113](https://github.com/raghu-3113). No license file is included.
