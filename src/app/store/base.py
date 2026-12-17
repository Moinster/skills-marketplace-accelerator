"""Storage interface. Each "kind" is a collection of JSON documents keyed by ``id``."""
from __future__ import annotations

from abc import ABC, abstractmethod

KINDS = ("marketplaces", "skills", "grants", "submissions", "events", "likes")


class Store(ABC):
    @abstractmethod
    def get(self, kind: str, doc_id: str) -> dict | None: ...

    @abstractmethod
    def put(self, kind: str, doc: dict) -> dict: ...

    @abstractmethod
    def delete(self, kind: str, doc_id: str) -> None: ...

    @abstractmethod
    def all(self, kind: str) -> list[dict]: ...

    def query(self, kind: str, **equals) -> list[dict]:
        return [d for d in self.all(kind) if all(d.get(k) == v for k, v in equals.items())]

    def count(self, kind: str) -> int:
        return len(self.all(kind))
