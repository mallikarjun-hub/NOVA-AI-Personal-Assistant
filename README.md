# NOVA Natural AI — Universal App Launcher v3.3

NOVA combines natural AI conversation with scoped local desktop tasks. This is a PySide6 app for macOS (basic UI is cross-platform).

## Installation (Mac)

```bash
cd ~/Downloads/NOVA_All_Apps_Complete
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
nano .env
python main.py
```

Paste a valid API key in `.env` only; do not share or commit it. API use may incur billing charges. Restart NOVA after editing `.env`.

**Voice:** `python -m pip install -r requirements-voice.txt`. On macOS, if PyAudio fails, run `brew install portaudio` then retry. Grant microphone permission in System Settings.

## Try these

- `Hey NOVA` — instant local friendly greeting (works without API)
- `Explain machine learning like a friend` — AI answer
- `Explain that using an everyday example` — follow-up aware AI conversation
- `Open YouTube` — desktop browser action
- `Open Spotify`, `Open WhatsApp`, `Open Discord`, `Open Zoom` — attempt to launch any installed macOS app by name
- `25 * 4` — safe local calculator
- `My name is Naveen` — store profile
- `Create a Python file called primes.py to print prime numbers and open it in Visual Studio Code` — AI authors file, desktop worker writes it
- `Create an HTML file called portfolio.html with a modern landing page` — another file type
- `Create a notes.txt file with a study plan for tomorrow` — text file

Files go to `~/Documents/NOVA_Generated_Code/`. **NOVA never overwrites an existing file and never executes generated programs.** Supports text/code types including `.py`, `.html`, `.css`, `.js`, `.java`, `.cpp`, `.txt`, `.md`, `.json`, `.csv`, `.sql`, `.svg` and more. It cannot directly create PDFs, Word documents, executables or binary images. One file per request. Only the explicit fixed workspace is writable by the authoring function.

VS Code must be installed for opening it from NOVA (`open -a "Visual Studio Code"`).

## How it works

- Rule-based local commands take priority (date/time, arithmetic, general installed macOS app launching, browser, profile commands).
- Explicit `create/write/make` file requests are sent to OpenAI for structured file content; result is validated and saved through `app/commands/file_authoring.py`. No model-generated shell command is run.
- Everything else is regular conversational OpenAI chat with recent context from local JSON memory.
- File authoring and AI chat use background Qt threads. Microphone and optional speech use the existing worker logic.

**Limits:** The project is not an unrestricted computer-control agent. It cannot independently click through apps, execute code, control every program, or manipulate arbitrary user files. Generated code should be inspected before running. Model answers can be wrong. Active API key, internet access and API billing are required for cloud AI functions. If AI fails, greetings and other local commands still work. Avoid asking NOVA to save passwords or private secrets into chat history.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
```

## Troubleshooting empty AI response

Earlier configuration used `gpt-5-mini` with a relatively small output token budget, which can exhaust its budget before visible text is generated. The updated default is `gpt-4.1-mini`; check model access and billing for your key. An empty response now raises a descriptive error; do not interpret it as a completed desktop action.


## Natural conversation and voice
NOVA has a natural, friendly conversation style with no romantic greetings or pet names.
The selected macOS voice (including feminine voices such as Samantha if installed) still works.
Previous romantic settings are ignored automatically, even if an older user profile exists.
Try "Hey NOVA", "How was your day?", or any regular question.

## General Mac app opening (no PIN or speaker recognition)
NOVA can launch installed macOS apps by name using the system `open -a` service. Examples: `Open WhatsApp`, `Hey NOVA, open Spotify`, `Can you please open Discord?`, `Open Zoom`, `Open Visual Studio Code`. Ask `Show installed apps` to list apps found in standard app folders. Uninstalled apps return a clear error. This action opens an app but does not click its controls or send messages. It is macOS-specific and does not promise every differently named or hidden app will resolve.

The PIN, voice biometrics, voice enrollment, WhatsApp sending, and alarms are **not** included. Optional voice input/output and feminine voice preferences remain available.

For a fresh install, create `.venv` first with `python3 -m venv .venv`, then activate it; the ZIP intentionally contains no virtual environment.
