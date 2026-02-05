import os

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="ShopMonitor Vision AI", version="0.1.0")
BILLING_API_URL = os.getenv("BILLING_API_URL", "http://billing_api:8000")


class DetectionEvent(BaseModel):
    bill_id: str
    camera_id: str
    observed_items_count: int = Field(ge=0)
    billed_items_count: int = Field(ge=0)
    clip_start_second: int = Field(ge=0)
    clip_end_second: int = Field(ge=0)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/vision/events")
async def ingest_detection(event: DetectionEvent) -> dict:
    reconcile_url = f"{BILLING_API_URL}/billing/reconcile"
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            response = await client.post(reconcile_url, json=event.model_dump())
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"Failed to reconcile event: {exc}") from exc

    return {
        "status": "processed",
        "reconcile_result": response.json(),
    }
