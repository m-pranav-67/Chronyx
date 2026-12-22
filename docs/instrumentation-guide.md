# Chronyx (AstraQ) — Service Instrumentation Guide

> **Protocol Note**: Chronyx Phase 2 accepts **Chronyx-specific JSON** at `/api/v1/telemetry/{metrics,traces,logs}`. These are **not** standard OTLP/HTTP protobuf or OTLP JSON endpoints.

## 1. Register Your Service
Ensure your `service_id` is declared in the Chronyx YAML configuration (`POST /api/v1/discovery/parse`). Telemetry for unregistered `service_id`s is rejected.

## 2. Example Python Client (Illustrative)
```python
from datetime import datetime, timezone
import httpx

BASE = "http://localhost:8000/api/v1/telemetry"
now = datetime.now(timezone.utc).isoformat()

# 1. Submit metric sample
httpx.post(f"{BASE}/metrics", json={
    "metrics": [{
        "service_id": "api-gateway",
        "metric_name": "cpu.utilization",
        "metric_value": 34.2,
        "unit": "%",
        "timestamp": now,
    }]
})

# 2. Submit trace span
httpx.post(f"{BASE}/traces", json={
    "spans": [{
        "trace_id": "trace-001",
        "span_id": "span-001",
        "service_id": "api-gateway",
        "operation_name": "GET /users",
        "start_time": now,
        "end_time": now,
        "duration_ms": 0.0,
        "status": "OK",
        "span_kind": "CLIENT",
        "attributes": {"peer.service": "user-service"},
    }]
})

# 3. Submit structured log
httpx.post(f"{BASE}/logs", json={
    "logs": [{
        "service_id": "api-gateway",
        "timestamp": now,
        "severity": "INFO",
        "message": "Handled GET /users",
        "trace_id": "trace-001",
        "span_id": "span-001",
    }]
})
```
