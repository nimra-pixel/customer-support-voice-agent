#!/usr/bin/env python3
"""Customer Support Voice Agent -- Dynamic Variables Webhook.

Telnyx AI Assistant Builder calls this webhook at the start of each call.
We return real-time context that gets injected into the assistant's system
prompt as {{variable}} placeholders.

Flow:
  1. Caller dials your Telnyx number (or connects via the WebRTC widget)
  2. Telnyx POSTs call metadata to /webhooks/dynamic-variables
  3. We verify the Ed25519 signature, look up live context, and return JSON
  4. Telnyx substitutes each key into the matching {{placeholder}} in the
     assistant's Instructions, then the conversation begins

Replace the stub functions with real lookups (status page, ticketing
system, CRM) when you go beyond the demo.
"""

import logging
import os
import time
from datetime import datetime, timezone

import telnyx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("voice-agent")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

TELNYX_API_KEY: str = os.getenv("TELNYX_API_KEY", "")
TELNYX_PUBLIC_KEY: str = os.getenv("TELNYX_PUBLIC_KEY", "")
SKIP_SIGNATURE_CHECK: bool = os.getenv("SKIP_SIGNATURE_CHECK", "false").lower() == "true"

telnyx_client = telnyx.Telnyx(api_key=TELNYX_API_KEY, public_key=TELNYX_PUBLIC_KEY)

app = FastAPI(
    title="Customer Support Voice Agent -- Dynamic Variables Webhook",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Live context lookups (replace stubs with real integrations)
# ---------------------------------------------------------------------------


def get_system_status() -> str:
    """Stub. Production: query your status page / uptime monitor API."""
    return "All systems operational"


def get_active_incidents() -> str:
    """Stub. Production: query PagerDuty / OpsGenie / your incident tracker."""
    return "None"


def get_queue_wait() -> str:
    """Stub. Production: query your support queue (Zendesk, Freshdesk, etc.)."""
    return "Under 2 minutes"


def lookup_caller(phone_number: str | None) -> dict:
    """Stub. Production: CRM lookup by caller ID -> name, plan, open tickets.

    Returning caller-specific vars lets the agent greet people by name and
    reference their account -- just add matching {{placeholders}} to the
    assistant Instructions in the portal.
    """
    if not phone_number:
        return {"caller_name": "there", "caller_plan": "unknown"}
    # Example: return crm.find_by_phone(phone_number)
    return {"caller_name": "there", "caller_plan": "unknown"}


def get_live_context(payload: dict) -> dict:
    """Assemble all dynamic variables for this call."""
    call_data = payload.get("data", {}).get("payload", {})
    caller = call_data.get("from")  # E.164 caller ID when dialed by phone

    now = datetime.now(timezone.utc)
    context = {
        "system_status": get_system_status(),
        "todays_incidents": get_active_incidents(),
        "current_queue_wait": get_queue_wait(),
        "business_hours": "Monday to Friday, 9AM to 5PM EST; Saturday, 9AM to 1PM EST",
        "support_email": "support@bank.com",
        "current_datetime_utc": now.strftime("%A, %d %B %Y, %H:%M UTC"),
        **lookup_caller(caller),
    }
    log.info("Injecting context for caller=%s: %s", caller, context)
    return context


# ---------------------------------------------------------------------------
# Webhook endpoint
# ---------------------------------------------------------------------------


@app.post("/webhooks/dynamic-variables")
async def dynamic_variables(request: Request) -> JSONResponse:
    """Called by Telnyx at the start of each call.

    Docs: https://developers.telnyx.com/docs/inference/ai-assistants/dynamic-variables
    """
    raw_body = await request.body()

    if not SKIP_SIGNATURE_CHECK:
        try:
            telnyx_client.webhooks.unwrap(
                raw_body.decode("utf-8"), dict(request.headers)
            )
        except Exception:
            log.warning("Rejected webhook with invalid signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = await request.json()
    except Exception:
        payload = {}

    return JSONResponse(get_live_context(payload))


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "timestamp": int(time.time())})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
