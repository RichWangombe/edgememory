from __future__ import annotations

from fastapi import APIRouter, Request, HTTPException
from ..config import settings

import stripe

router = APIRouter()


@router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    if not settings.stripe_webhook_secret:
        # accept in demo mode
        return {"received": True, "demo": True}
    try:
        event = stripe.Webhook.construct_event(payload, sig, settings.stripe_webhook_secret)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Handle metered billing events as needed
    return {"received": True}
