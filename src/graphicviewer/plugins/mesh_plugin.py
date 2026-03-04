from __future__ import annotations

import pathlib
import uuid

import numpy as np
import pyvista as pv
import trimesh

from ..models import Entity
from ..plugin_base import LoaderPlugin


class MeshLoaderPlugin(LoaderPlugin):
    name = "mesh"
    _supported = {".stl", ".obj", ".amf", ".off"}

    def can_load(self, path: str) -> bool:
        return pathlib.Path(path).suffix.lower() in self._supported

    def load(self, path: str, layer: str) -> list[Entity]:
        loaded = trimesh.load(path, force="scene")
        entities: list[Entity] = []

        if isinstance(loaded, trimesh.Scene):
            geoms = loaded.geometry.items()
        else:
            geoms = [(pathlib.Path(path).stem, loaded)]

        for name, geom in geoms:
            if not isinstance(geom, trimesh.Trimesh):
                continue
            poly = self._to_polydata(geom)
            entities.append(
                Entity(
                    entity_id=str(uuid.uuid4()),
                    name=str(name),
                    path=path,
                    layer=layer,
                    geometry=poly,
                    entity_type="mesh",
                    style="surface",
                    color=(0.75, 0.75, 0.75),
                )
            )

        if not entities:
            raise ValueError(f"No mesh geometry found in {path}")

        return entities

    @staticmethod
    def _to_polydata(mesh: trimesh.Trimesh) -> pv.PolyData:
        vertices = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.faces)
        if faces.size == 0:
            return pv.PolyData(vertices)
        face_cells = np.hstack([np.full((faces.shape[0], 1), 3), faces]).astype(np.int64)
        return pv.PolyData(vertices, face_cells)
