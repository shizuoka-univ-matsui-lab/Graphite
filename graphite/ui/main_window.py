import tkinter as tk
from graphite.ui.toolbar import Toolbar
from graphite.ui.editor_panel import EditorPanel
from graphite.plot.canvas_handler import CanvasHandler


class MainWindow:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self._setup_ui()

    def _setup_ui(self):
        # 1. ツールバーの配置
        self.toolbar = Toolbar(self.root, self.controller)
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        # 2. メイン領域の分割 (PanedWindow)
        self.paned = tk.PanedWindow(
            self.root, orient=tk.HORIZONTAL, sashwidth=4, bg="#cccccc")
        self.paned.pack(fill=tk.BOTH, expand=True)

        # 3. 左側：グラフエリア
        self.plot_container = tk.Frame(self.paned)
        self.canvas_handler = CanvasHandler(self.plot_container)
        # Controller があれば CanvasHandler に渡して内部でイベントを接続させる
        try:
            if hasattr(self.canvas_handler, 'set_controller'):
                self.canvas_handler.set_controller(self.controller)
            else:
                # 互換性のため従来の connect_click を試す
                self.canvas_handler.connect_click(
                    self.controller.on_canvas_click)
        except Exception:
            pass
        self.paned.add(self.plot_container, width=900)

        # 4. 右側：編集パネル
        self.editor_panel = EditorPanel(self.paned, self.controller)
        self.paned.add(self.editor_panel, width=500)

    def refresh_layout(self):
        """ウィンドウ全体の状態を最新の設定に合わせて更新"""
        self.editor_panel.refresh_property_list()
