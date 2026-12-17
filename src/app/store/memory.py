"""In-memory store, optionally persisted to a JSON file (local development and tests)."""
from __future__ import annotations

import copy
import json
import os
import threading

from .base import KINDS, Store


class MemoryStore(Store):
    def __init__(self, path: str | None = None):
        self._lock = threading.RLock()
        self._path = path
        self._data: dict[str, dict[str, dict]] = {k: {} for k in KINDS}
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            for k in KINDS:
                self._data[k] = {d["id"]: d for d in loaded.get(k, [])}

    def _save(self):
        if not self._path:
            return
        os.makedirs(os.path.dirname(os.path.abspath(self._path)), exist_ok=True)
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({k: list(v.values()) for k, v in self._data.items()}, fh, indent=1)
        os.replace(tmp, self._path)

    def get(self, kind, doc_id):
        with self._lock:
            d = self._data[kind].get(doc_id)
            return copy.deepcopy(d) if d else None

    def put(self, kind, doc):
        with self._lock:
            self._data[kind][doc["id"]] = copy.deepcopy(doc)
            self._save()
            return copy.deepcopy(doc)

    def delete(self, kind, doc_id):
        with self._lock:
            self._data[kind].pop(doc_id, None)
            self._save()

    def all(self, kind):
        with self._lock:
            return copy.deepcopy(list(self._data[kind].values()))
