# 3D 图形查看工具

基于 Python + Qt + PyVista 的插件化 3D 图形查看器原型。

## 已实现能力
- GUI 应用，支持加载三角网格与点云数据。
- 插件系统：内置网格插件、TXT 点云插件，并支持 `plugins/*.py` 外部扩展。
- 文件 IO：支持 `stl / obj / amf / off / txt`。
- 自定义 TXT 格式：
  - `(x,y,z)` 点云
  - `(x,y,z,label)` 带标签点云（自动按 label 着色）
  - `(x,y,z,dx,dy,dz)` 矢量点云（每个点附加归一化方向箭头）
- 显示：
  - `flat` / `phong` 着色切换
  - 实体单独设置颜色与渲染模式（surface / wireframe / points）
  - 选中高亮（黄色包围框）
  - 图层（Layer）分组管理
- 导航：
  - 左侧树显示图层和文件项
  - 鼠标悬停显示完整路径
  - 双击文件项隐藏/恢复显示，双击图层可批量切换显示
- 工具：
  - 统计：显示选中对象顶点数与面/单元数
  - 曲线：对选中点云执行三次样条拟合（闭合/非闭合）

## 环境
- Python 3.10+
- macOS / Windows（Ubuntu 可选）

## 安装
```bash
python3 -m pip install -r requirements.txt
```

## 运行
```bash
python3 -m graphicviewer.main
```

或安装为命令：
```bash
python3 -m pip install -e .
graphicviewer
```

## 打包为 App
### macOS（生成 `.app`）
```bash
python3 -m pip install -r requirements-build.txt
./scripts/build_app.sh
```

输出目录：
- `dist/GraphicViewer.app`

### Windows（生成 `.exe`）
在 Windows 终端执行：
```bash
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm packaging/GraphicViewer.spec
```

输出目录：
- `dist/GraphicViewer/GraphicViewer.exe`

## 目录结构
```text
src/graphicviewer/
  main.py
  models.py
  plugin_base.py
  plugin_manager.py
  plugins/
    mesh_plugin.py
    txt_point_plugin.py
  ui/
    main_window.py
```

## 可扩展插件示例
在项目根目录新建 `plugins/my_plugin.py`，并实现 `register(manager)`：
```python
from graphicviewer.plugin_base import LoaderPlugin

class MyLoader(LoaderPlugin):
    name = "my_loader"

    def can_load(self, path: str) -> bool:
        return path.endswith(".foo")

    def load(self, path: str, layer: str):
        return []


def register(manager):
    manager.register(MyLoader())
```
