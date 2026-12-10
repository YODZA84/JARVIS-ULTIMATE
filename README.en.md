# JARVIS ULTIMATE

Personal assistant for Windows inspired by JARVIS (Iron Man): black-and-cyan holographic interface, French commands, PC control with permissions, designed for a modest PC (Ryzen 3 3200G, 14 GB RAM, 128 GB SSD).

**[Version française → README.md](README.md)**

## Project status

Developed step by step. **Current version: 0.3.0 (steps 1 to 4).**

| Step | Content | Status |
|---|---|---|
| 1 | Futuristic UI, permissions, history, SYSTEM MONITOR, time/date/system commands | Available |
| 2 | PC CONTROL CENTER (permissions, history, emergency stop) | Available |
| 3 | APP CONTROL: apps, folders, volume, windows, web search | Available |
| 3b | File management (copy, move, rename), brightness | Planned |
| 4 | AI CORE (light local AI + optional remote API) and MEMORY CORE | Available |
| 5 | VOICE CORE: French speech recognition, male/female voices, "JARVIS" wake word | Planned |
| 6 | WEB SEARCH, AUTOMATION, routines | Planned |
| 7 | Final documentation and stable release | Planned |

Version 0.2.0 answers time/date/system questions (in French), opens and closes apps ("ouvre Chrome", "ferme Discord"), opens your folders, controls the volume, switches windows, opens websites and runs Google searches, and keeps an action history. conversation with an AI (local or remote), memories and a task list. Voice (microphone and spoken replies) is **not available yet**.

## Installation

**Installer (recommended):** download `install.exe` from the repository's **Releases** page and run it. A portable `JARVIS-portable-windows.zip` is also provided. Windows SmartScreen may warn because the program is unsigned ("More info" → "Run anyway").

**From source** (Windows 10/11, Python 3.10+, WebView2):

```bat
git clone https://github.com/YODZA84/JARVIS-ULTIMATE.git
cd JARVIS-ULTIMATE
scripts\setup.bat
scripts\run.bat
```

Headless check: `python main.py --selftest`

## Local AI with Ollama (recommended for this PC)

JARVIS never downloads a model. Install [Ollama](https://ollama.com/download), then run `ollama pull qwen2.5:1.5b` (about 1 GB; alternative: `llama3.2:3b`, about 2 GB — see [ollama.com/library](https://ollama.com/library)). In JARVIS: AI CORE → **Tester l'IA** (test the AI). Local mode only accepts this computer (127.0.0.1).

### Free online AI, no credit card (example: Groq)
Create a key at console.groq.com/keys (email signup), put `JARVIS_API_KEY=your_key` in `%APPDATA%\JARVIS-ULTIMATE\.env`, then SETTINGS → mode "Distante", URL `https://api.groq.com/openai/v1`, a model name from the Groq console (for example `llama-3.3-70b-versatile`), save, and use AI CORE → "Tester l'IA". Free tiers have rate limits and can change; your questions are sent to the service.

Optional remote mode: SETTINGS → "Distante", an **https** OpenAI-compatible URL and a model name; put the key in a `.env` file as `JARVIS_API_KEY=...` (`%APPDATA%\JARVIS-ULTIMATE\.env` when installed). Never publish `.env`. In remote mode your questions are sent to the chosen service.

## Building

- Local: `scripts\build_windows.bat` → `dist\JARVIS\JARVIS.exe`
- Installer: install [Inno Setup 6](https://jrsoftware.org/isinfo.php), then `iscc /DMyAppVersion=0.1.0 installer\jarvis.iss` → `Output\install.exe` (the uninstaller `unins000.exe` is generated automatically).
- GitHub Actions: tests on every push to `main`; pushing a `v*` tag builds `JARVIS.exe`, `install.exe` and the portable ZIP, and publishes them to Releases.

## Security

Actions are classified as **simple** (run directly), **sensitive** (Allow / Deny dialog), **critical** (extra confirmation: type `CONFIRMER`) or **forbidden** (never run: disabling security, bypassing UAC, registry writes). Unknown actions are treated as critical. Every decision is logged and an emergency stop halts automations. JARVIS never bypasses Windows permissions.

## Privacy

No API keys in the repository (copy `.env.example` to `.env`, which is git-ignored). Data stays on your PC. No AI model is downloaded automatically; the whole project must stay under 30 GB.

## Updating

Installed version: run the new `install.exe` (data in `%APPDATA%` is kept). Source: `git pull` then `pip install -r requirements.txt`.

## Known issues

| Issue | Fix |
|---|---|
| Blank window on launch | Install the [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) runtime |
| `python` not found | Reinstall Python with "Add Python to PATH" |
| SmartScreen warning | Unsigned program: "More info" → "Run anyway" |
| GPU info unavailable | PowerShell must be able to read Win32_VideoController |
| Choppy animation | Settings → lower the frame rate or disable animations |

## License

MIT, see [LICENSE](LICENSE).
