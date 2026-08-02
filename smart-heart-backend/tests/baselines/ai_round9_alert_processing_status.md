# AI Alignment Round 9 — Alerts and Processing Status

วันที่ตรวจ: 2026-08-02
สถานะ: PASS (local only; not deployed or migrated on GCP)

## Decision

Round 9 implements a non-diagnostic in-app attention workflow. It is separate from Round 8 probability indicators and secondary alerts.

An alert is eligible only when:

```text
session.status == completed
safety_decision == PASSED
risk_level == High
```

No probability threshold is used. Refused, failed, moderate-risk, and low-risk sessions do not produce `high_risk_attention`.

## Contract artifact

- Path: `smartheart_hybrid_engine_v1/operational/alert_processing_contract.json`
- Version: `smartheart-alert-processing-v1.0.0`
- SHA-256: `a185490c12602510fbdbdb37046fb609524e2d2e2b446c153164b983a6acfd80`
- Delivery: `in_app_polling`
- Idempotency key: `{session_id}:high_risk_attention:v1`

## Processing lifecycle

The API keeps lifecycle status separate from the AI label:

```text
uploaded -> processing -> completed | refused | failed
```

`GET /v1/sessions/{session_id}/status` is available before an analysis row exists and returns a safe message, timestamps, terminal state, retryability, and a `stalled` marker after 15 minutes without an update. Session and alert endpoints enforce the existing ownership/access-permission policy.

## Consumer behavior

- Patient App shows the review notice only for a valid result with an alert.
- Dashboard directory/history shows `Requires attention` independently of lifecycle status and primary label.
- Dashboard detail shows alert title, message, and non-diagnostic disclaimer.
- Refused results continue to show raw ECG according to Round 8 but never show a high-risk attention alert.

## Database migration

`migrations/20260802_add_alert_processing_contract.sql` adds lifecycle timestamps/messages, versioned alert audit fields, an idempotency unique index, and a query index. It backfills legacy rows before enforcing NOT NULL fields.

## Verification

- Round 9 service/API tests: 9 passed
- Full backend Round 0–9 suite: 103 passed
- Python compile: passed
- Dashboard production build: passed
- Flutter analysis on the six changed ECG contract files: no issues found (rerun outside the filesystem sandbox so Flutter could access its tool cache)

## Safety limitations

This prototype does not provide diagnosis, emergency dispatch, push-delivery guarantees, or probability-threshold alerts. Users must not rely on the in-app notice for emergency response.
