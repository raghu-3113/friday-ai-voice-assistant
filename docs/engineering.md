# Engineering notes

## What changed and why

The original eight-file project had a working concept with separate Python files for conversation, speech and wake matching. The upgrade keeps those responsibilities and the original CLI entry point.

| Starting point | Change | Reason |
| --- | --- | --- |
| 137 pinned packages with five missing imports | Three core packages and two audio dependencies | Text users can skip native PortAudio installation. |
| Groq initialized during import | Optional provider selected at startup | Local commands can run without an account. |
| Mutable global history and a different prompt after reset | Per-session name and a deque of eight complete AI exchanges | Bounds growth, preserves the prompt and excludes failed requests. |
| “Hi, explain TCP” matched a greeting | Match complete intents and explicit introductions | Avoid dropping the actual question or guessing a name from “I'm tired”. |
| Standalone Jarvis detector | Optional Friday or Jarvis activation before each CLI turn | Reuse the recognizer and keep a command spoken after the wake word. |
| Indefinite capture, hidden failures and temporary MP3s | Capture limits, specific recovery messages and in-memory WAV | Keep text usable when audio fails. |
| No graphical interface or automated checks | Local web UI, unit and HTTP tests, Chromium and CI | Make interview demos repeatable without credentials. |

## Design decisions for an interview

**Trace a request.** A typed message enters through the CLI or a same-origin JSON POST. The conversation object normalizes text, rejects empty or oversized input and matches deterministic commands. For other questions, it constructs a system message, previous complete turns and the new question. After a nonempty response it stores the pair. The interface shows the answer before attempting optional playback.

**Why split local commands from model inference?** Reading the clock or resetting memory requires predictable behavior. Exact command matching also prevents a request such as “translate goodbye” from exiting the assistant. The tradeoff is limited phrasing. Unrecognized requests can go to Groq when enabled.

**Why eight turns?** Eight turns give a simple retention limit. The optimal size is unmeasured. Each input is limited to 1,200 characters. GPT-OSS has a 768-token budget including reasoning. Other models use 180 tokens. Turn count alone cannot guarantee a model's token budget. A future evaluation could compare task completion and input tokens for several window sizes.

**What happens during failure?** Silence or unintelligible audio does not become a prompt. A microphone or recognition failure switches the CLI to keyboard mode. A failed completion leaves the previous history intact. The browser retains the draft after a failed text request. A playback error leaves the response readable.

**What protects the local web server?** Only three static assets are served. JSON requests require the loopback host and same origin, a bounded body and an idle session. A lock prevents two simultaneous commands from mutating memory. The page renders messages as text and uses a restrictive content security policy. Local processes can forge HTTP headers. Never expose this service through a public tunnel.

**What would a hosted version need?** Browser-side recording with permission, authenticated isolated sessions, transport security, quotas, retention controls and a deployment review. The current Python microphone uses server hardware. Moving it unchanged to a remote host would capture there.

## Two-minute demo

1. Start `python main.py --web` without credentials. Show local time and introduce yourself with “My name is Sam”.
2. Ask “What is my name?”, reset, then ask again. Explain the difference between the local profile and AI history.
3. Ask a general question. Show how missing credentials leave the question editable.
4. Show the tests for bounded memory and provider failures. If an account is available, restart with credentials and compare the local and Groq source labels.

## Audio and provider release checks

Run on a trusted machine with consent from anyone nearby. Only enable services you intend to use.

- Check the default input and output devices and operating-system permissions. Use `python main.py --check` to inspect configuration without printing keys.
- Run `python main.py --mute`. Test silence, unclear speech, a recognizable name and an unavailable microphone. Confirm keyboard fallback on a device error.
- Run `python main.py --wake`. Check both “Friday, time” and the two-step “Jarvis” followed by “help”. Verify that “it is Friday” does not trigger the command.
- Ask a general question and a follow-up with Groq configured. Verify the configured model is available. Check the handling of an expired key without sharing it.
- Enable Deepgram. Check intelligible audio, mute and disconnect behavior. In the browser, review a dictated draft and confirm it is sent only after submission.

## How to evaluate quality

The automated checks cover application behavior. Speech accuracy and factual reliability require separate evaluation. For a future benchmark, gather consented test utterances with reference transcripts, keep speakers separate across development and evaluation sets, and report word error rate per noise condition. Measure wake false accepts per hour, missed activations and median and p95 end-to-end latency. Review generated answers for correctness on a fixed question set and record the model ID and date.

## Contributing

Use a feature branch. Add a regression test for a bug, run the checks in the [README](../README.md) and document any new data sent to a provider. Capture UI changes with the keyless script and review the images before copying them into `docs/images/`. Keep credentials, personal transcripts and raw audio out of commits.
