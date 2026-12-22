"""Time-series metric aggregation for Phase 2, M4."""

from datetime import datetime, timezone
from typing import Dict, List, Literal

from pydantic import BaseModel

from app.telemetry.models import MetricSample

AggregationType = Literal["latest", "min", "max", "avg", "count", "sum", "rate"]


class MetricBucket(BaseModel):
    """Single UTC-aligned aggregated metric bucket."""

    bucket_start: datetime
    value: float
    sample_count: int


def aggregate_metrics(
    samples: List[MetricSample],
    aggregation: AggregationType,
    interval_seconds: int,
) -> List[MetricBucket]:
    """Aggregate metric samples into UTC-aligned time buckets.

    - Does not fabricate empty buckets.
    - For `rate`, computes positive delta per second across ordered samples,
      handling counter resets and skipping single-sample buckets.
    """
    if not samples:
        return []

    buckets: Dict[int, List[MetricSample]] = {}
    for s in samples:
        epoch = int(s.timestamp.timestamp())
        bucket_epoch = (epoch // interval_seconds) * interval_seconds
        buckets.setdefault(bucket_epoch, []).append(s)

    result: List[MetricBucket] = []
    for bucket_epoch in sorted(buckets.keys()):
        group = sorted(buckets[bucket_epoch], key=lambda x: x.timestamp)
        values = [g.metric_value for g in group]

        if aggregation == "latest":
            val = values[-1]
        elif aggregation == "min":
            val = min(values)
        elif aggregation == "max":
            val = max(values)
        elif aggregation == "avg":
            val = sum(values) / len(values)
        elif aggregation == "count":
            val = float(len(values))
        elif aggregation == "sum":
            val = sum(values)
        elif aggregation == "rate":
            if len(group) < 2:
                continue
            dt = (group[-1].timestamp - group[0].timestamp).total_seconds()
            if dt <= 0:
                continue
            delta = 0.0
            for prev, curr in zip(group, group[1:]):
                if curr.metric_value >= prev.metric_value:
                    delta += curr.metric_value - prev.metric_value
                else:
                    # Counter reset detected
                    delta += curr.metric_value
            val = delta / dt
        else:
            raise ValueError(f"Unsupported aggregation: {aggregation}")

        result.append(
            MetricBucket(
                bucket_start=datetime.fromtimestamp(bucket_epoch, tz=timezone.utc),
                value=round(val, 6),
                sample_count=len(group),
            )
        )

    return result
