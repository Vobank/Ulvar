# Security Policy

Ulvar is a local desktop AI assistant for Windows. It runs a small Flask server and a model (local via
Ollama, or optionally a cloud API), and in agent mode the model can call "skills" that control the PC.
This document describes what the code actually does. Please read the PC-control section before
turning the agent on.

## What is encrypted, and how

- Conversations (`data/conversations/*.enc`), memory (`data/memory.enc`) and projects (`data/projects.enc`)
  are encrypted with Fernet (`cryptography` library: AES-128-CBC + HMAC-SHA256) - see `store.py`.
- The Fernet key is generated on first use and stored **in the same folder**, as `data/.key`. It is not derived
  from the PIN or any password. So the encryption only protects the `.enc` files if they are copied *without*
  the key file (for example a partial backup or sync). Anyone who can read the whole `data` folder can decrypt it.
- Not encrypted: `data/settings.json` (contains the PIN, the optional cloud API key and the optional Tavily key
  in plain text) and `data/recent.json` (conversation ids).
- The PIN (default `0000`) is only a UI lock. `/api/unlock` just compares the string; the other API
  endpoints do not require it and it does not feed into the encryption.

## What the server listens on, and who can reach it

- The Flask server binds to `127.0.0.1:5099` (loopback only) and is not reachable from other machines
  unless you change the code or forward the port yourself. The app window (pywebview) loads that address.
- The API has **no authentication and no CSRF/Origin checks**. Any program running on your PC, and
  potentially any web page open in your browser (a cross-site request to `http://127.0.0.1:5099`, or DNS
  rebinding), can send requests to it. This includes reading settings (`GET /api/settings` returns the API keys
  and PIN), reading conversations, changing settings such as `allow_dangerous`, and starting the agent
  (`POST /api/agent`). Do not browse untrusted sites while the app is running if you have enabled agent mode.
- Model traffic: with the local engine, requests go to Ollama on `127.0.0.1:11434`. If you switch the engine
  to "api", your messages are sent to the API base URL you configure (default `https://openrouter.ai/api/v1`)
  with your key. Web search (`web_search*` skills: DuckDuckGo/Wikipedia, or Tavily if you add a key) and several skills
  (weather, currency, translation, downloads, page fetching) make outgoing requests to the internet.

## What PC control can do

In agent mode the model chooses from a curated list of skills (`agent.py`, `CURATED`) and runs them with
the arguments it generates. Among them: run arbitrary shell commands (`run_command`, `shell=True`) and Python
code (`run_python`), read/write/delete files, kill processes, mouse/keyboard control, screenshots, clipboard,
download files, open URLs and programs, power actions (shutdown/restart/lock).

- Actions listed in `DANGEROUS` (for example `run_command`, `run_python`, `delete_file`, `kill_process`,
  `shutdown_pc`, `move_path`, `git_push`) are skipped unless the setting "allow dangerous actions"
  (`allow_dangerous`) is on. This is a single on/off switch, not a per-action confirmation prompt.
- Other skills in the list are **not** gated, including `write_file`, `read_file`, `type_text`, `mouse_click`,
  `hotkey`, `download_file`, `clipboard_set`, `open_app`, `open_url`. A model, or text it reads from a web page or
  file (prompt injection), could misuse them. Local models make mistakes.
- Agent work is capped at 8 tool-call steps per request, but there is no sandbox: skills run with the
  privileges of your Windows user.

## Recommendations

- Keep "allow dangerous actions" off unless you are actively supervising the task, and turn it off afterwards.
- Change the PIN (the `pin` value in `data/settings.json`) and treat it as a screen lock only. For real protection use full-disk encryption (BitLocker)
  and a locked Windows account; do not put the `data` folder in a shared or synced location.
- Do not browse untrusted sites in your regular browser while the agent mode is enabled.
- Use a cloud API key with a spending limit, and remember that anything you send in "api" mode leaves your PC.
- Keep Ollama bound to localhost (its default).
- Do not share the `data` folder or `settings.json` when asking for support.

## Supported versions

There are no tagged releases. Only the latest commit on the `main` branch is supported.

## Reporting a vulnerability

Please do not open a public issue. Use GitHub private vulnerability reporting: open the
[Security tab](https://github.com/Vobank/Ulvar/security) of this repository and choose "Report a vulnerability".
Reports are handled on a best-effort basis.
