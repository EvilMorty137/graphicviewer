from __future__ import annotations

import importlib.util
import pathlib
from typing import Iterable

from .models import Entity
from .plugin_base import LoaderPlugin
from .plugins.mesh_plugin import MeshLoaderPlugin
from .plugins.txt_point_plugin import TxtPointCloudPlugin


class PluginManager:
    def __init__(self) -> None:
        self._loaders: list[LoaderPlugin] = [MeshLoaderPlugin(), TxtPointCloudPlugin()]

    def register(self, loader: LoaderPlugin) -> None:
        self._loaders.append(loader)

    def load_external_plugins(self, plugin_dir: str | pathlib.Path) -> None:
        plugin_path = pathlib.Path(plugin_dir)
        if not plugin_path.exists():
            return

        for file in plugin_path.glob("*.py"):
            spec = importlib.util.spec_from_file_location(file.stem, file)
            if spec is None or spec.loader is None:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "register"):
                mod.register(self)

    def loaders(self) -> Iterable[LoaderPlugin]:
        return tuple(self._loaders)

    def load_file(self, path: str, layer: str) -> list[Entity]:
        for loader in self._loaders:
            if loader.can_load(path):
                return loader.load(path, layer)
        raise ValueError(f"No plugin can load file: {path}")
