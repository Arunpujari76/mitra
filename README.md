# MITRA AI desktop assistant

MITRA is a local Python desktop assistant with a CustomTkinter dashboard, a FastAPI service bound to `127.0.0.1:8765`, Gemini-backed chat, optional voice I/O, and SQLite memory/history. Desktop actions are deliberately limited to opening validated HTTP(S) URLs and reading system information; the assistant does not execute shell commands or perform destructive system changes.

## Requirements

- Python 3.12 or newer
- Windows, macOS, or Linux with Tk support
- A Gemini API key for conversational responses
- A microphone backend (optional) for voice input; PyAudio is not bundled because its availability varies by platform

## Install and run on Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` in `.env`, then start the application:

```powershell
python -m mitra
```

The desktop app starts the API automatically. The local API is available at `http://127.0.0.1:8765`, with an interactive schema at `/docs` and a persistent chat WebSocket at `ws://127.0.0.1:8765/ws`. If the Gemini key is unset, the dashboard/API remain available and chat returns a clear configuration error.

Voice input is a user-triggered, single recording. Say “Hey Mitra” in the selected language to submit a request. Speech-to-text uses SpeechRecognition's online Google recognizer and requires network access plus microphone support; Kannada is requested as `kn-IN` but recognition quality is provided by that service and is not guaranteed. If microphone or speech libraries are unavailable, text chat remains usable. pyttsx3 output is best-effort and failures do not stop the app.

## API overview

- `GET /health`, `GET /system`
- `POST /chat` with `{"text":"Hello","language":"en-US"}` (`kn-IN` is also accepted)
- `POST /actions` with `{"action":"open_url","parameters":{"url":"https://example.com"}}` or `{"action":"get_system_info"}`
- `GET/POST /memory`, `DELETE /memory/{id}`, `GET /history`
- `WS /ws`: send JSON chat requests and receive response/error JSON frames; the connection stays open for subsequent messages

## Tests

```powershell
python -m pytest
```
