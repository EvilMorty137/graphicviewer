from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pyvista as pv


@dataclass
class Entity:
    entity_id: str
    name: str
    path: str
    layer: str
    geometry: pv.PolyData
    entity_type: str
    style: str = "surface"
    color: tuple[float, float, float] = (0.7, 0.7, 0.7)
    visible: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)
    actors: list[Any] = field(default_factory=list)

    @property
    def vertex_count(self) -> int:
        return int(self.geometry.n_points)

    @property
    def face_count(self) -> int:
        return int(self.geometry.n_cells)
