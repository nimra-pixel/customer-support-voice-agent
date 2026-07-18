# Customer Support Voice Agent

Voice AI agent that answers calls end to end using the **Telnyx AI Assistant
Builder** (STT + LLM + TTS + telephony in one portal) plus a **FastAPI
Dynamic Variables webhook** that injects live context into every call.

## Part 1 — Telnyx portal setup (no code)

Everything below happens at [portal.telnyx.com](https://portal.telnyx.com).

1. **Sign up and fund your balance.** New accounts need a small top-up
   (card payment in USD) before you can buy numbers or run inference.
2. **Get credentials** — Account Settings → API Keys:
   - Copy your **API Key** (starts with `KEY...`)
   - Switch to the **Public Key** tab → copy your **Ed25519 public key**
3. **Create the assistant** — left sidebar → AI → **AI Assistants** →
   Create New → Blank Template:
   - Paste the system prompt from `system_prompt.txt` into **Instructions**
   - Set **Greeting**: `Hi, thanks for calling support. How can I help you today?`
   - **Agent tab** → Model: `moonshotai/Kimi-K2.5` (runs on Telnyx
     Inference, no external API key)
   - Pick a **Voice** you like (defaults are fine to start)
   - **Save**
4. **Test in the portal.** Click **Test** inside the assistant — it opens a
   built-in web call. You can iterate on the prompt here before touching
   any code or buying a number.
5. **(Optional) Buy a phone number** and assign it to the assistant so it
   answers real calls. If you skip this, the browser widget still works.
6. **Widget tab** → copy the embed snippet → paste it into `demo.html`
   where the comment indicates. Open `demo.html` in a browser to talk to
   the agent over WebRTC.

## Part 2 — Run the webhook

```bash
cd voice-support-agent
uv venv && source .venv/bin/activate
uv pip install -e .
cp .env.example .env        # then fill in your two Telnyx keys
python main.py
```

Expose it publicly (dev):

```bash
ngrok http 8000
```

Copy the `https://xxxx.ngrok-free.app` URL, then in the assistant's
**Dynamic Variables** section set the webhook URL to:

```
https://xxxx.ngrok-free.app/webhooks/dynamic-variables
```

Now every call starts with a POST to your server; whatever JSON you return
fills the `{{placeholders}}` in the Instructions.

Quick local test (bypasses signature check):

```bash
SKIP_SIGNATURE_CHECK=true python main.py &
curl -X POST localhost:8000/webhooks/dynamic-variables \
     -H 'Content-Type: application/json' -d '{}'
```

## Part 3 — Make it yours

- Replace the stub functions in `main.py` (`get_system_status`,
  `get_queue_wait`, `lookup_caller`) with real API calls.
- Edit the knowledge base section of `system_prompt.txt` — it lives inline
  in the prompt, so no vector DB or retrieval pipeline is needed. Works
  well up to a few thousand words of KB text.
- Add new `{{variables}}` to the prompt and matching keys in
  `get_live_context()` — they pair up by name.

## Architecture

```
Caller / WebRTC widget
        │
        ▼
Telnyx  (STT ── LLM (Kimi-K2.5) ── TTS, number routing, history)
        │  POST at call start
        ▼
FastAPI /webhooks/dynamic-variables   ← you are here
        │  {"system_status": ..., "caller_name": ...}
        ▼
Injected into {{placeholders}} in the assistant's Instructions
```
