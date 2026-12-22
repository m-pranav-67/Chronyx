"""Telemetry-based runtime dependency correlation engine."""

from datetime import datetime
from typing import Dict, List, Tuple

from app.core.database import InventoryStore
from app.telemetry.evidence import RuntimeDependencyRecord
from app.telemetry.models import SpanRecord
from app.telemetry.storage import TelemetryStorage


class RuntimeDependencyCorrelator:
    """Correlates distributed trace spans with declared service dependencies.

    Convention: A -> B means service A depends on service B.
    """

    def __init__(
        self,
        storage: TelemetryStorage,
        inventory_store: InventoryStore,
    ) -> None:
        self.storage = storage
        self.inventory_store = inventory_store

    def correlate(self, limit: int = 500) -> List[RuntimeDependencyRecord]:
        """Correlate persisted spans and declared inventory into classified dependencies."""
        services = self.inventory_store.get_services()
        known_ids = {s.id for s in services}
        spans = self.storage.get_recent_spans(limit=limit)

        # Map (source, target) -> aggregated evidence
        observed_map: Dict[Tuple[str, str], Dict] = {}
        unverified_map: Dict[Tuple[str, str], Dict] = {}

        for sp in spans:
            if sp.service_id not in known_ids:
                continue

            # Require explicit destination evidence (e.g. peer.service or rpc.service on CLIENT/PRODUCER span)
            attrs = sp.attributes or {}
            peer_service = attrs.get("peer.service") or attrs.get("rpc.service")
            server_addr = attrs.get("server.address") or attrs.get("network.peer.address")

            if isinstance(peer_service, str) and peer_service.strip():
                target = peer_service.strip()
                if target == sp.service_id:
                    continue
                key = (sp.service_id, target)
                target_bucket = observed_map if target in known_ids else unverified_map
                self._accumulate(target_bucket, key, sp, "span_peer_service")
            elif isinstance(server_addr, str) and server_addr.strip():
                target = server_addr.strip()
                if target == sp.service_id:
                    continue
                key = (sp.service_id, target)
                self._accumulate(unverified_map, key, sp, "span_server_address")

        results: List[RuntimeDependencyRecord] = []
        observed_keys = set(observed_map.keys())

        # 1. OBSERVED relationships
        for (src, tgt), info in observed_map.items():
            results.append(
                RuntimeDependencyRecord(
                    source_service_id=src,
                    target_service_id=tgt,
                    relationship_type="depends_on",
                    evidence_type=info["evidence_type"],
                    classification="OBSERVED",
                    first_observed_at=info["first"],
                    last_observed_at=info["last"],
                    observation_count=info["count"],
                    trace_ids=sorted(info["trace_ids"])[:20],
                    span_ids=sorted(info["span_ids"])[:20],
                    evidence_summary=f"Observed {info['count']} span(s) with destination '{tgt}'.",
                )
            )

        # 2. DECLARED_ONLY relationships (declared in inventory, not yet observed)
        for svc in services:
            for dep in svc.dependencies:
                if (svc.id, dep.target) not in observed_keys:
                    results.append(
                        RuntimeDependencyRecord(
                            source_service_id=svc.id,
                            target_service_id=dep.target,
                            relationship_type=dep.type,
                            evidence_type="declared_config",
                            classification="DECLARED_ONLY",
                            observation_count=0,
                            evidence_summary="Declared in service configuration; no runtime trace evidence yet.",
                        )
                    )

        # 3. UNVERIFIED candidate relationships
        for (src, tgt), info in unverified_map.items():
            results.append(
                RuntimeDependencyRecord(
                    source_service_id=src,
                    target_service_id=tgt,
                    relationship_type="depends_on",
                    evidence_type=info["evidence_type"],
                    classification="UNVERIFIED",
                    first_observed_at=info["first"],
                    last_observed_at=info["last"],
                    observation_count=info["count"],
                    trace_ids=sorted(info["trace_ids"])[:20],
                    span_ids=sorted(info["span_ids"])[:20],
                    evidence_summary=f"Candidate destination '{tgt}' not matched to a known inventory service.",
                )
            )

        self.storage.store_runtime_dependencies(results)
        return results

    @staticmethod
    def _accumulate(
        bucket: Dict[Tuple[str, str], Dict],
        key: Tuple[str, str],
        sp: SpanRecord,
        evidence_type: str,
    ) -> None:
        if key not in bucket:
            bucket[key] = {
                "evidence_type": evidence_type,
                "first": sp.start_time,
                "last": sp.end_time,
                "count": 0,
                "trace_ids": set(),
                "span_ids": set(),
            }
        entry = bucket[key]
        entry["count"] += 1
        if sp.start_time < entry["first"]:
            entry["first"] = sp.start_time
        if sp.end_time > entry["last"]:
            entry["last"] = sp.end_time
        entry["trace_ids"].add(sp.trace_id)
        entry["span_ids"].add(sp.span_id)
