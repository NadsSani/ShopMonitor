import json
import os
from datetime import datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel
from redis import Redis

app = FastAPI(title="ShopMonitor Alert Gateway", version="0.1.0")
redis_client = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
ALERT_WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL", "")


class Alert(BaseModel):
    severity: str
    type: str
    title: str
    bill_id: str
    camera_id: str
    clip_window: dict
    meta: dict


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/alerts")
def list_alerts(limit: int = 20) -> list[dict]:
    items = redis_client.lrange("shop_alerts", 0, max(0, limit - 1))
    return [json.loads(item) for item in items]


@app.post("/alerts")
async def create_alert(alert: Alert) -> dict:
    payload = {
        "timestamp": datetime.utcnow().isoformat(),
        **alert.model_dump(),
        "recommended_action": (
            f"Open camera {alert.camera_id} from second "
            f"{alert.clip_window.get('from_second')} to {alert.clip_window.get('to_second')}"
        ),
    }
    redis_client.lpush("shop_alerts", json.dumps(payload))

    if ALERT_WEBHOOK_URL:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(ALERT_WEBHOOK_URL, json=payload)

    return {"status": "queued", "alert": payload}
