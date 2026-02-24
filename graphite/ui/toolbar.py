import tkinter as tk


class Toolbar(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bd=1, relief=tk.RAISED, bg="#f0f0f0")
        self.controller = controller  # MainAppのインスタンスを受け取る
        self._crosshair_var = tk.BooleanVar(value=False)
        self._tooltip_var = tk.BooleanVar(value=True)
        self._setup_file_menu()
        self._setup_edit_menu()
        self._setup_view_menu()

    def _setup_file_menu(self):
        # File メニュー（ドロップダウン）を作る
        file_mb = tk.Menubutton(
            self, text="File", relief=tk.FLAT, padx=10, pady=5)
        file_menu = tk.Menu(file_mb, tearoff=0)

        # Project open (graphite) と Import CSV を分ける
        file_menu.add_command(label="Open Project...",
                              command=self.controller.load_project)
        file_menu.add_command(label="Import CSV...",
                              command=self.controller.load_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Save Project...",
                              command=self.controller.save_project)
        file_menu.add_command(label="Export Image...",
                              command=self.controller.export_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Save Style...",
                              command=self.controller.save_template)
        file_menu.add_command(label="Load Style...",
                              command=self.controller.load_template)
        file_menu.add_separator()
        file_menu.add_command(label="Batch Export...",
                              command=self.controller.batch_export_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.controller.root.quit)

        file_mb.config(menu=file_menu)
        file_mb.pack(side=tk.LEFT, padx=2)
        # マウスオーバーでタイトルにヒントを表示
        file_mb.bind(
            "<Enter>", lambda e: self.controller.root.title("Graphite - File"))
        file_mb.bind(
            "<Leave>", lambda e: self.controller.root.title("Graphite"))

    def _setup_edit_menu(self):
        edit_mb = tk.Menubutton(
            self, text="Edit", relief=tk.FLAT, padx=10, pady=5)
        edit_menu = tk.Menu(edit_mb, tearoff=0)

        edit_menu.add_command(label="Undo (Ctrl+Z)",
                              command=self.controller.undo)
        edit_menu.add_command(label="Redo (Ctrl+Y)",
                              command=self.controller.redo)
        edit_menu.add_separator()
        edit_menu.add_command(label="Reset to Default",
                              command=self.controller.reset_to_default)

        edit_mb.config(menu=edit_menu)
        edit_mb.pack(side=tk.LEFT, padx=2)
        edit_mb.bind(
            "<Enter>", lambda e: self.controller.root.title("Graphite - Edit"))
        edit_mb.bind(
            "<Leave>", lambda e: self.controller.root.title("Graphite"))

    def _setup_view_menu(self):
        view_mb = tk.Menubutton(
            self, text="View", relief=tk.FLAT, padx=10, pady=5)
        view_menu = tk.Menu(view_mb, tearoff=0)

        view_menu.add_checkbutton(label="Crosshair Cursor",
                                  variable=self._crosshair_var,
                                  command=self._toggle_crosshair)
        view_menu.add_checkbutton(label="Data Point Tooltip",
                                  variable=self._tooltip_var,
                                  command=self._toggle_tooltip)
        view_menu.add_separator()
        view_menu.add_command(label="Zoom Reset",
                              command=self.controller.zoom_reset)
        view_menu.add_command(label="Zoom Undo",
                              command=self.controller.zoom_undo)

        view_mb.config(menu=view_menu)
        view_mb.pack(side=tk.LEFT, padx=2)
        view_mb.bind(
            "<Enter>", lambda e: self.controller.root.title("Graphite - View"))
        view_mb.bind(
            "<Leave>", lambda e: self.controller.root.title("Graphite"))

    def _toggle_crosshair(self):
        try:
            self.controller.main_window.canvas_handler.toggle_crosshair(
                self._crosshair_var.get())
        except Exception:
            pass

    def _toggle_tooltip(self):
        try:
            self.controller.main_window.canvas_handler.toggle_tooltip(
                self._tooltip_var.get())
        except Exception:
            pass
