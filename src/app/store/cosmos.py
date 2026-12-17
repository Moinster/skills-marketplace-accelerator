"""Azure Cosmos DB (NoSQL) store. Authenticates with the app's managed identity - no keys.

One container per kind, partition key ``/id``. A short read cache keeps catalog pages fast;
writes from this replica invalidate it immediately, other replicas refresh within CACHE_SECONDS.
"""
from __future__ import annotations

import threading
import time

from azure.cosmos import CosmosClient, PartitionKey, exceptions
from azure.identity import DefaultAzureCredential

from .base import KINDS, Store

CACHE_SECONDS = 10


class CosmosStore(Store):
    def __init__(self, endpoint: str, database: str, create_if_missing: bool = False):
        self._client = CosmosClient(endpoint, credential=DefaultAzureCredential())
        if create_if_missing:  # local dev against an emulator / account you own
            db = self._client.create_database_if_not_exists(database)
            for k in KINDS:
                db.create_container_if_not_exists(id=k, partition_key=PartitionKey(path="/id"))
        self._db = self._client.get_database_client(database)
        self._containers = {k: self._db.get_container_client(k) for k in KINDS}
        self._cache: dict[str, tuple[float, list[dict]]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _clean(doc: dict) -> dict:
        return {k: v for k, v in doc.items() if not k.startswith("_")}

    def _invalidate(self, kind: str):
        with self._lock:
            self._cache.pop(kind, None)

    def get(self, kind, doc_id):
        try:
            return self._clean(self._containers[kind].read_item(doc_id, partition_key=doc_id))
        except exceptions.CosmosResourceNotFoundError:
            return None

    def put(self, kind, doc):
        out = self._containers[kind].upsert_item(doc)
        self._invalidate(kind)
        return self._clean(out)

    def delete(self, kind, doc_id):
        try:
            self._containers[kind].delete_item(doc_id, partition_key=doc_id)
        except exceptions.CosmosResourceNotFoundError:
            pass
        self._invalidate(kind)

    def all(self, kind):
        with self._lock:
            hit = self._cache.get(kind)
            if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
                return [dict(d) for d in hit[1]]
        items = [self._clean(d) for d in self._containers[kind].query_items(
            "SELECT * FROM c", enable_cross_partition_query=True)]
        with self._lock:
            self._cache[kind] = (time.monotonic(), items)
        return [dict(d) for d in items]

    def query(self, kind, **equals):
        if not equals:
            return self.all(kind)
        where = " AND ".join(f"c.{k} = @{k}" for k in equals)
        params = [{"name": f"@{k}", "value": v} for k, v in equals.items()]
        return [self._clean(d) for d in self._containers[kind].query_items(
            f"SELECT * FROM c WHERE {where}", parameters=params, enable_cross_partition_query=True)]
