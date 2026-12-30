---
title: Idempotent Webhook Ingestion and Raw-Body Verification
status: active
observations:
  - Observation/acme-retry-window
  - Observation/acme-signature-header
code_links:
  - codebase: Codebase/webhook-bridge
    locations:
      - internal/ingest/handler.go#VerifyAndDecode
      - internal/ingest/handler.go#raw-body-before-json
      - internal/store/{dedup,events}.go
    verified_by:
      - internal/ingest/handler_test.go#TestDuplicateDeliveryAndRawSignature
---
## content
### Problem
Upstream retries duplicate events for 24 hours and signs raw HTTP payload bytes before any JSON parsing.

### Decision & Rationale
Verify HMAC against buffered raw bytes before decoding JSON, then deduplicate by `(provider, event_id)` in persistent storage before enqueuing downstream work.

### Rejected Alternatives & Non-Goals
- **In-memory LRU dedup cache**: Rejected because restarts within the 24-hour retry window would re-emit duplicate events.
- **Re-ordering out-of-order deliveries in the bridge**: Non-goal; downstream consumers handle sequence checks by event timestamp instead of buffering deliveries here.

### Re-check Triggers
Re-verify if Acme changes its retry window, header format, or webhook API version.
