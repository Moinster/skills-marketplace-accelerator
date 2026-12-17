from __future__ import annotations

from ..config import Settings
from .base import KINDS, Store
from .memory import MemoryStore


def create_store(settings: Settings) -> Store:
    if settings.store == "cosmos":
        from .cosmos import CosmosStore  # imported lazily so tests need no Azure SDK
        return CosmosStore(settings.cosmos_endpoint, settings.cosmos_database)
    if settings.store == "file":
        return MemoryStore(settings.data_file)
    return MemoryStore()


__all__ = ["KINDS", "Store", "MemoryStore", "create_store"]
