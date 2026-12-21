"""In-memory state store for Phase 1 service inventory and graph data.

Phase 1 uses an explicit thread-safe in-memory store rather than a persistent
database. This keeps the foundation lightweight while providing a clean
interface that can later be backed by a persistent store.
"""

from threading import Lock
from typing import Dict, List, Optional

from app.schemas.service import Service


class InventoryStore:
    """Thread-safe in-memory store for discovered services."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._services: Dict[str, Service] = {}

    def set_services(self, services: List[Service]) -> None:
        """Replace the current service inventory with a new list of services."""
        with self._lock:
            self._services = {service.id: service for service in services}

    def get_services(self) -> List[Service]:
        """Return all currently stored services."""
        with self._lock:
            return list(self._services.values())

    def get_service(self, service_id: str) -> Optional[Service]:
        """Return a single service by ID, or None if not found."""
        with self._lock:
            return self._services.get(service_id)

    def clear(self) -> None:
        """Clear all stored services."""
        with self._lock:
            self._services.clear()

    def count(self) -> int:
        """Return the number of stored services."""
        with self._lock:
            return len(self._services)


inventory_store = InventoryStore()


def get_inventory_store() -> InventoryStore:
    """FastAPI dependency provider for the inventory store."""
    return inventory_store
