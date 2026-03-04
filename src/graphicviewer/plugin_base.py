from __future__ import annotations

from abc import ABC, abstractmethod

from .models import Entity


class LoaderPlugin(ABC):
    name: str = "base"

    @abstractmethod
    def can_load(self, path: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def load(self, path: str, layer: str) -> list[Entity]:
        raise NotImplementedError
