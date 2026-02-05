from datetime import datetime
from typing import List

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="ShopMonitor Billing API", version="0.1.0")


class BillLine(BaseModel):
    sku: str
    product_name: str
    quantity: int = Field(gt=0)
    unit_price_inr: float = Field(gt=0)


class BillRequest(BaseModel):
    store_id: str
    cashier_id: str
    lines: List[BillLine]


class BillRecord(BillRequest):
    bill_id: str
    created_at: datetime


BILLS: dict[str, BillRecord] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/billing/bills", response_model=BillRecord)
async def create_bill(payload: BillRequest) -> BillRecord:
    bill_id = f"BILL-{len(BILLS) + 1:06d}"
    bill = BillRecord(**payload.model_dump(), bill_id=bill_id, created_at=datetime.utcnow())
    BILLS[bill_id] = bill
    return bill


@app.get("/billing/bills/{bill_id}", response_model=BillRecord)
def get_bill(bill_id: str) -> BillRecord:
    bill = BILLS.get(bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    return bill


class CheckoutObservation(BaseModel):
    bill_id: str
    observed_items_count: int = Field(ge=0)
    billed_items_count: int = Field(ge=0)
    camera_id: str
    clip_start_second: int = Field(ge=0)
    clip_end_second: int = Field(ge=0)


@app.post("/billing/reconcile")
async def reconcile_observation(observation: CheckoutObservation) -> dict:
    mismatch = observation.observed_items_count - observation.billed_items_count
    if mismatch <= 0:
        return {"status": "clear", "message": "No billing mismatch detected"}

    alert_payload = {
        "severity": "high",
        "type": "billing_mismatch",
        "title": f"Possible under-billing detected ({mismatch} items)",
        "bill_id": observation.bill_id,
        "camera_id": observation.camera_id,
        "clip_window": {
            "from_second": observation.clip_start_second,
            "to_second": observation.clip_end_second,
        },
        "meta": observation.model_dump(),
    }

    gateway_url = "http://alert_gateway:8002/alerts"
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            response = await client.post(gateway_url, json=alert_payload)
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"Failed to send alert: {exc}") from exc

    return {"status": "flagged", "mismatch_count": mismatch}
