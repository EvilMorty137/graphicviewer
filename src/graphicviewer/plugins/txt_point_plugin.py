from __future__ import annotations

import pathlib
import re
import uuid

import numpy as np
import pyvista as pv

from ..models import Entity
from ..plugin_base import LoaderPlugin


class TxtPointCloudPlugin(LoaderPlugin):
    name = "txt_point_cloud"
    _supported = {".txt"}

    def can_load(self, path: str) -> bool:
        return pathlib.Path(path).suffix.lower() in self._supported

    def load(self, path: str, layer: str) -> list[Entity]:
        points = self._load_txt_points(path)
        cols = points.shape[1]

        if cols not in {3, 4, 6}:
            raise ValueError(
                "TXT point cloud must have 3, 4, or 6 columns: "
                "(x,y,z), (x,y,z,label), or (x,y,z,dx,dy,dz)"
            )

        poly = pv.PolyData(points[:, :3])
        metadata: dict[str, object] = {}
        entity_type = "point_cloud"

        if cols == 4:
            labels = points[:, 3].astype(int)
            poly["labels"] = labels
            metadata["labels"] = labels
            entity_type = "labeled_point_cloud"

        if cols == 6:
            vectors = points[:, 3:6]
            norms = np.linalg.norm(vectors, axis=1)
            nonzero = norms > 0
            vectors[nonzero] = vectors[nonzero] / norms[nonzero][:, None]
            poly["vectors"] = vectors
            metadata["vectors"] = vectors
            entity_type = "vector_point_cloud"

        return [
            Entity(
                entity_id=str(uuid.uuid4()),
                name=pathlib.Path(path).stem,
                path=path,
                layer=layer,
                geometry=poly,
                entity_type=entity_type,
                style="points",
                color=(0.2, 0.8, 0.95),
                metadata=metadata,
            )
        ]

    @staticmethod
    def _load_txt_points(path: str) -> np.ndarray:
        rows: list[list[float]] = []
        splitter = re.compile(r"[\s,;]+")

        with open(path, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip().replace("(", "").replace(")", "")
                if not line or line.startswith("#"):
                    continue
                tokens = [tok for tok in splitter.split(line) if tok]
                try:
                    rows.append([float(tok) for tok in tokens])
                except ValueError as exc:
                    raise ValueError(f"Invalid numeric row in {path}: {raw_line.strip()}") from exc

        if not rows:
            raise ValueError(f"No point data found in {path}")

        width = len(rows[0])
        if any(len(r) != width for r in rows):
            raise ValueError(f"Inconsistent column count in {path}")

        return np.asarray(rows, dtype=float)
