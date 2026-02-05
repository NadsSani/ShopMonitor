# ShopMonitor (Docker-based Billing + AI CCTV Monitoring)

This repository gives you a **production-style starter architecture** for an India-focused billing and shop-monitoring platform:

- GST-ready billing service scaffold (extendable to invoice, HSN/SAC, GST breakup, QR/e-invoice workflows).
- AI CCTV event ingestion service for checkout mismatch/malpractice detection.
- Alert gateway that stores incidents and forwards them to mobile-notification webhooks.
- Docker Compose stack for local deployment.

## Why this design

For your use case ("billed less than product given"), the end-to-end flow is:

1. Billing software creates a bill with line items.
2. Vision AI service ingests a CCTV detection event for the same checkout/bill.
3. Reconciliation compares observed vs billed quantities.
4. If mismatch detected, an alert is created.
5. Alert contains camera and clip-window details so admin can open exact footage on mobile.

## Services

- `billing_api` (`:8000`)
  - Create/read bills
  - Reconcile observed checkout counts vs billed counts
  - Emits high-severity alert on mismatch
- `vision_ai` (`:8001`)
  - Accepts AI detection events from CCTV pipeline
  - Calls billing reconciliation endpoint
- `alert_gateway` (`:8002`)
  - Stores alert feed in Redis
  - Optionally forwards alert to mobile webhook (FCM/WhatsApp/SMS bridge)
- `postgres` (`:5432`)
  - Billing persistence placeholder
- `redis` (`:6379`)
  - Fast incident/event queue and alert history

## Quick start

```bash
docker compose up --build -d
```

Health checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8002/health
```

## Demo workflow

### 1) Create a bill

```bash
curl -X POST http://localhost:8000/billing/bills \
  -H "Content-Type: application/json" \
  -d '{
    "store_id":"IND-001",
    "cashier_id":"CASH-22",
    "lines":[
      {"sku":"TEA500","product_name":"Tea 500g","quantity":1,"unit_price_inr":230},
      {"sku":"BIS001","product_name":"Biscuits","quantity":1,"unit_price_inr":40}
    ]
  }'
```

### 2) Send AI detection event (mismatch)

```bash
curl -X POST http://localhost:8001/vision/events \
  -H "Content-Type: application/json" \
  -d '{
    "bill_id":"BILL-000001",
    "camera_id":"POS_CAM_03",
    "observed_items_count":4,
    "billed_items_count":2,
    "clip_start_second":130,
    "clip_end_second":175
  }'
```

### 3) Fetch admin alerts

```bash
curl http://localhost:8002/alerts
```

You will receive an alert with a recommended action like:

- `Open camera POS_CAM_03 from second 130 to 175`

## Mobile alert integration

Set `ALERT_WEBHOOK_URL` in `docker-compose.yml` under `alert_gateway` to your notification backend endpoint.
That backend can push to:

- Firebase Cloud Messaging (Android/iOS app)
- WhatsApp Business API
- SMS (India gateways like MSG91, Gupshup, etc.)

## India billing compliance TODO checklist

Use this scaffold and implement:

- GST invoice structure (CGST/SGST/IGST split)
- HSN/SAC mapping
- State-wise tax logic
- E-invoice/E-way bill integration if turnover threshold applies
- UPI QR on invoice
- Audit trail for cashier actions
- Data retention and role-based access

## Security and operations

- Add JWT auth + RBAC before production
- Use managed PostgreSQL/Redis and backups
- Encrypt CCTV footage references and PII
- Add queue (Kafka/RabbitMQ) if camera volume is large
- Add model observability for false-positive reduction

## Suggested next milestone

- Replace count-based mismatch with product-level detection:
  - Object tracking on POS counter
  - SKU recognition / barcode cross-verification
  - Confidence threshold with human-in-loop review
