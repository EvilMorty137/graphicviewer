from __future__ import annotations

import pathlib

import numpy as np
import pyvista as pv
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from pyvistaqt import QtInteractor
from scipy.interpolate import splev, splprep

from ..models import Entity
from ..plugin_manager import PluginManager


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Graphic Viewer")
        self.resize(1400, 900)

        self.plugin_manager = PluginManager()
        self.plugin_manager.load_external_plugins(pathlib.Path.cwd() / "plugins")

        self.entities: dict[str, Entity] = {}
        self.layer_items: dict[str, QTreeWidgetItem] = {}
        self.entity_items: dict[str, QTreeWidgetItem] = {}
        self.selected_entity_id: str | None = None
        self.highlight_actor = None

        self._build_ui()
        self._build_actions()

    def _build_ui(self) -> None:
        root = QWidget(self)
        layout = QHBoxLayout(root)
        self.setCentralWidget(root)

        sidebar = QWidget(root)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeWidget(sidebar)
        self.tree.setHeaderLabels(["Layers / Files"])
        self.tree.itemClicked.connect(self._on_tree_clicked)
        self.tree.itemDoubleClicked.connect(self._on_tree_double_clicked)
        side_layout.addWidget(self.tree)

        self.layer_picker = QComboBox(sidebar)
        self.layer_picker.setEditable(True)
        self.layer_picker.addItem("Default")
        side_layout.addWidget(QLabel("Import layer:"))
        side_layout.addWidget(self.layer_picker)

        add_layer_btn = QPushButton("Add Layer", sidebar)
        add_layer_btn.clicked.connect(self._create_layer)
        side_layout.addWidget(add_layer_btn)

        self.style_combo = QComboBox(sidebar)
        self.style_combo.addItems(["surface", "wireframe", "points"])
        self.style_combo.currentTextChanged.connect(self._apply_selected_style)
        side_layout.addWidget(QLabel("Entity render mode:"))
        side_layout.addWidget(self.style_combo)

        color_btn = QPushButton("Set Entity Color", sidebar)
        color_btn.clicked.connect(self._pick_entity_color)
        side_layout.addWidget(color_btn)

        side_layout.addStretch(1)
        layout.addWidget(sidebar, 1)

        self.plotter = QtInteractor(root)
        layout.addWidget(self.plotter.interactor, 4)

    def _build_actions(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        open_action = QAction("Open", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_files)
        file_menu.addAction(open_action)

        view_menu = self.menuBar().addMenu("View")
        self.shading_combo = QComboBox(self)
        self.shading_combo.addItems(["phong", "flat"])
        self.shading_combo.currentTextChanged.connect(self._set_shading_mode)
        self.menuBar().setCornerWidget(self.shading_combo, Qt.TopRightCorner)

        tool_menu = self.menuBar().addMenu("Tools")
        stats_action = QAction("Statistics", self)
        stats_action.triggered.connect(self._show_statistics)
        tool_menu.addAction(stats_action)

        curve_action = QAction("Fit Cubic Spline", self)
        curve_action.triggered.connect(self._fit_curve)
        tool_menu.addAction(curve_action)

        _ = view_menu

    def _create_layer(self) -> None:
        name, ok = QInputDialog.getText(self, "Add Layer", "Layer name:")
        if not ok or not name.strip():
            return
        name = name.strip()
        if name not in self.layer_items:
            self._ensure_layer_item(name)
        if self.layer_picker.findText(name) < 0:
            self.layer_picker.addItem(name)
        self.layer_picker.setCurrentText(name)

    def _open_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Open geometry files",
            "",
            "Geometry (*.stl *.obj *.amf *.off *.txt);;All files (*)",
        )
        if not files:
            return

        layer = self.layer_picker.currentText().strip() or "Default"
        self._ensure_layer_item(layer)

        for file_path in files:
            try:
                entities = self.plugin_manager.load_file(file_path, layer)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.critical(self, "Load failed", f"{file_path}\n{exc}")
                continue

            for entity in entities:
                self.entities[entity.entity_id] = entity
                self._render_entity(entity)
                self._add_entity_to_tree(entity)

        self.plotter.reset_camera()

    def _ensure_layer_item(self, layer: str) -> QTreeWidgetItem:
        if layer in self.layer_items:
            return self.layer_items[layer]

        item = QTreeWidgetItem([layer])
        item.setData(0, Qt.UserRole, {"kind": "layer", "layer": layer})
        self.tree.addTopLevelItem(item)
        self.layer_items[layer] = item

        if self.layer_picker.findText(layer) < 0:
            self.layer_picker.addItem(layer)
        return item

    def _add_entity_to_tree(self, entity: Entity) -> None:
        layer_item = self._ensure_layer_item(entity.layer)
        item = QTreeWidgetItem([entity.name])
        item.setToolTip(0, entity.path)
        item.setData(0, Qt.UserRole, {"kind": "entity", "entity_id": entity.entity_id})
        layer_item.addChild(item)
        layer_item.setExpanded(True)
        self.entity_items[entity.entity_id] = item

    def _render_entity(self, entity: Entity) -> None:
        for actor in entity.actors:
            self.plotter.remove_actor(actor, render=False)
        entity.actors.clear()

        if entity.entity_type == "vector_point_cloud":
            self._render_vector_point_cloud(entity)
        else:
            self._render_regular_entity(entity)

        self._set_entity_visibility(entity, entity.visible)
        self._set_entity_shading(entity)
        self.plotter.render()

    def _render_regular_entity(self, entity: Entity) -> None:
        kwargs = {
            "name": entity.entity_id,
            "style": entity.style,
            "color": entity.color,
            "render_points_as_spheres": True,
            "point_size": 7.0,
            "show_scalar_bar": False,
            "reset_camera": False,
            "pickable": True,
        }

        if entity.entity_type == "labeled_point_cloud" and "labels" in entity.geometry.array_names:
            kwargs.pop("color")
            kwargs["scalars"] = "labels"
            kwargs["cmap"] = "tab20"

        actor = self.plotter.add_mesh(entity.geometry, **kwargs)
        entity.actors.append(actor)

    def _render_vector_point_cloud(self, entity: Entity) -> None:
        points_actor = self.plotter.add_mesh(
            entity.geometry,
            name=f"{entity.entity_id}-points",
            style="points",
            color=entity.color,
            render_points_as_spheres=True,
            point_size=7.0,
            show_scalar_bar=False,
            reset_camera=False,
            pickable=True,
        )
        entity.actors.append(points_actor)

        diag = np.linalg.norm(entity.geometry.bounds[1::2] - entity.geometry.bounds[::2])
        factor = 0.04 * float(diag) if diag > 0 else 1.0
        arrows = entity.geometry.glyph(orient="vectors", factor=factor)
        arrows_actor = self.plotter.add_mesh(
            arrows,
            name=f"{entity.entity_id}-vectors",
            color=(0.95, 0.3, 0.15),
            reset_camera=False,
            show_scalar_bar=False,
        )
        entity.actors.append(arrows_actor)

    def _on_tree_clicked(self, item: QTreeWidgetItem) -> None:
        payload = item.data(0, Qt.UserRole)
        if not payload:
            return

        if payload["kind"] == "layer":
            self._set_selected_entity(None)
            return

        self._set_selected_entity(payload["entity_id"])

    def _on_tree_double_clicked(self, item: QTreeWidgetItem) -> None:
        payload = item.data(0, Qt.UserRole)
        if not payload:
            return

        if payload["kind"] == "layer":
            layer = payload["layer"]
            entity_ids = [eid for eid, e in self.entities.items() if e.layer == layer]
            if not entity_ids:
                return
            next_visibility = not all(self.entities[eid].visible for eid in entity_ids)
            for eid in entity_ids:
                self.entities[eid].visible = next_visibility
                self._set_entity_visibility(self.entities[eid], next_visibility)
                self._sync_item_visibility(self.entity_items[eid], next_visibility)
            return

        entity_id = payload["entity_id"]
        entity = self.entities[entity_id]
        entity.visible = not entity.visible
        self._set_entity_visibility(entity, entity.visible)
        self._sync_item_visibility(item, entity.visible)

    def _set_entity_visibility(self, entity: Entity, visible: bool) -> None:
        for actor in entity.actors:
            actor.SetVisibility(visible)
        self.plotter.render()

    def _sync_item_visibility(self, item: QTreeWidgetItem, visible: bool) -> None:
        color = QColor("black") if visible else QColor("gray")
        item.setForeground(0, color)

    def _set_selected_entity(self, entity_id: str | None) -> None:
        self.selected_entity_id = entity_id
        self._remove_highlight()

        if entity_id is None:
            return

        entity = self.entities[entity_id]
        self.style_combo.blockSignals(True)
        self.style_combo.setCurrentText(entity.style)
        self.style_combo.blockSignals(False)

        outline = entity.geometry.outline()
        self.highlight_actor = self.plotter.add_mesh(
            outline,
            name="__selection__",
            color="yellow",
            line_width=3,
            reset_camera=False,
        )
        self.plotter.render()

    def _remove_highlight(self) -> None:
        if self.highlight_actor is not None:
            self.plotter.remove_actor(self.highlight_actor, render=False)
            self.highlight_actor = None

    def _pick_entity_color(self) -> None:
        entity = self._selected_entity()
        if entity is None:
            QMessageBox.information(self, "No selection", "Select one entity first.")
            return

        color = QColorDialog.getColor(parent=self)
        if not color.isValid():
            return

        entity.color = (color.redF(), color.greenF(), color.blueF())
        self._render_entity(entity)
        self._set_selected_entity(entity.entity_id)

    def _apply_selected_style(self, style: str) -> None:
        entity = self._selected_entity()
        if entity is None:
            return

        if entity.entity_type in {"labeled_point_cloud", "point_cloud", "vector_point_cloud"}:
            if style == "wireframe":
                style = "points"

        entity.style = style
        self._render_entity(entity)
        self._set_selected_entity(entity.entity_id)

    def _set_shading_mode(self, mode: str) -> None:
        for entity in self.entities.values():
            self._set_entity_shading(entity, mode)
        self.plotter.render()

    def _set_entity_shading(self, entity: Entity, mode: str | None = None) -> None:
        shading = mode or self.shading_combo.currentText()
        interpolation = 2 if shading == "phong" else 0
        for actor in entity.actors:
            prop = actor.GetProperty()
            if entity.style == "points":
                continue
            prop.SetInterpolation(interpolation)

    def _show_statistics(self) -> None:
        entity = self._selected_entity()
        if entity is None:
            QMessageBox.information(self, "No selection", "Select one entity first.")
            return

        QMessageBox.information(
            self,
            "Entity statistics",
            f"Name: {entity.name}\nVertices: {entity.vertex_count}\nFaces/Cells: {entity.face_count}",
        )

    def _fit_curve(self) -> None:
        entity = self._selected_entity()
        if entity is None:
            QMessageBox.information(self, "No selection", "Select a point cloud first.")
            return

        if entity.entity_type not in {"point_cloud", "labeled_point_cloud", "vector_point_cloud"}:
            QMessageBox.warning(self, "Unsupported", "Curve fitting only supports point clouds.")
            return

        points = np.asarray(entity.geometry.points)
        if points.shape[0] < 4:
            QMessageBox.warning(self, "Insufficient points", "At least 4 points are required.")
            return

        closed = (
            QMessageBox.question(self, "Spline mode", "Fit a closed spline?") == QMessageBox.Yes
        )

        try:
            k = min(3, points.shape[0] - 1)
            tck, _ = splprep(points.T, s=0, k=k, per=bool(closed))
            u_new = np.linspace(0, 1, 300)
            fitted = np.array(splev(u_new, tck)).T
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Curve fitting failed", str(exc))
            return

        if closed:
            fitted = np.vstack([fitted, fitted[0]])

        spline = pv.Spline(fitted, len(fitted))
        curve_entity = Entity(
            entity_id=f"curve-{entity.entity_id}",
            name=f"{entity.name}-spline",
            path=entity.path,
            layer=entity.layer,
            geometry=spline,
            entity_type="curve",
            style="wireframe",
            color=(0.1, 0.95, 0.2),
        )

        self.entities[curve_entity.entity_id] = curve_entity
        self._render_entity(curve_entity)
        self._add_entity_to_tree(curve_entity)

    def _selected_entity(self) -> Entity | None:
        if self.selected_entity_id is None:
            return None
        return self.entities.get(self.selected_entity_id)
