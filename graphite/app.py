import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import json
import traceback

# 各モジュールからのインポート
from graphite.core import DataManager, ConfigManager
from graphite.core.config_manager import coerce_value
from graphite.ui.main_window import MainWindow


class GraphiteApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Graphite - High Performance Graph Designer")
        self.root.geometry("1400x900")

        # 1. ロジック・データ層の初期化
        self.data_manager = DataManager()
        self.config_manager = ConfigManager()

        # 状態管理用
        self.selected_filename = None

        # 2. UIレイアウトの構築
        self._setup_layout()

        # 3. キーバインドの設定
        self._setup_key_bindings()

    def _setup_layout(self):
        # MainWindow を作成して UI を構築
        self.main_window = MainWindow(self.root, self)

    def _setup_key_bindings(self):
        """矢印キーでの微調整をバインド"""
        self.root.bind("<Up>", lambda e: self.nudge(0, 1))
        self.root.bind("<Down>", lambda e: self.nudge(0, -1))
        self.root.bind("<Left>", lambda e: self.nudge(-1, 0))
        self.root.bind("<Right>", lambda e: self.nudge(1, 0))
        # Undo/Redo keybindings
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-y>", lambda e: self.redo())
        self.root.bind("<Control-Z>", lambda e: self.undo())
        self.root.bind("<Control-Y>", lambda e: self.redo())

    # --- Controller Methods (各モジュールからの呼び出し先) ---

    def load_csv(self):
        """CSV読み込みダイアログを開き、DataManagerに渡す"""
        paths = filedialog.askopenfilenames(filetypes=[("CSV Files", "*.csv")])
        if not paths:
            return

        loaded = []
        for p in paths:
            try:
                fname, df = self.data_manager.load_csv(p)
                loaded.append(fname)
            except Exception as e:
                messagebox.showerror("Error", str(e))

        # 読み込み後に UI を更新
        filenames = self.data_manager.get_all_filenames()
        self._update_data_ui(filenames)

    def _update_data_ui(self, filenames):
        """Treeviewとプロット管理UIの選択肢を更新"""

        # Treeviewをクリアして再構築
        tree = self.main_window.editor_panel.tree
        tree.delete(*tree.get_children())
        for f in filenames:
            parent = tree.insert("", "end", text=f, open=True)
            for col in self.data_manager.get_columns(f):
                tree.insert(parent, "end", text=col)

        # プロット管理UIのファイル選択肢を更新
        panel = self.main_window.editor_panel
        for plot_ui in panel.plot_uis.values():
            plot_ui.set_x_files(filenames)
            plot_ui.set_y_files(filenames)

    def on_plot_x_file_change(self, plot_index, x_file):
        """Plot X file changed"""
        self.config_manager.update_plot(plot_index, 'x_file', x_file)
        self.config_manager.update_plot(plot_index, 'x_col', '')  # Reset x_col
        cols = self.data_manager.get_columns(x_file)
        plot_ui = self.main_window.editor_panel.plot_uis.get(plot_index)
        if plot_ui:
            plot_ui.set_x_columns(cols)
        self.refresh_all()

    def on_plot_y_file_change(self, plot_index, y_file):
        """Plot Y file changed"""
        self.config_manager.update_plot(plot_index, 'y_file', y_file)
        self.config_manager.update_plot(plot_index, 'y_col', [])  # Reset y_col
        cols = self.data_manager.get_columns(y_file)
        plot_ui = self.main_window.editor_panel.plot_uis.get(plot_index)
        if plot_ui:
            plot_ui.set_y_columns(cols)
        self.refresh_all()

    def on_plot_change(self, plot_index, x_col, y_cols):
        """Plot X col or Y cols changed"""
        self.config_manager.update_plot(plot_index, 'x_col', x_col)
        self.config_manager.update_plot(plot_index, 'y_col', y_cols)
        self.refresh_all()

    def on_plot_remove(self, plot_index):
        """Remove plot definition"""
        self.config_manager.remove_plot(plot_index)
        self.main_window.editor_panel._refresh_plots_ui()
        self.refresh_all()

    def refresh_all(self):
        """Refresh canvas without regenerating plot UIs"""
        config = self.config_manager.get_config()
        self.main_window.canvas_handler.update_plot(self.data_manager, config)

    def on_property_change(self, target, key, value):
        """エディタで値が変更された時"""
        # Multiple plots環境では古いplot設定を変更しない
        plots = self.config_manager.get_plots()
        if plots and target == 'plot':
            # 複数プロット環境では plot 設定を無視（警告の必要性は検討）
            self.refresh_all()
            return

        # Special handling for xticks/yticks when per-data behavior is used
        try:
            if target in ('xticks', 'yticks'):
                cfg = self.config_manager.get_config(target) or {}
                # changing per_data flag itself
                if key == 'per_data':
                    self.config_manager.update_config(target, key, value)
                else:
                    # Always update main config so UI and canvas can read it
                    self.config_manager.update_config(target, key, value)

                    # Additionally update per_data map if applicable
                    per_data = cfg.get('per_data', False)
                    if per_data:
                        file_key = None
                        # 複数プロット環境では最初のプロットから取得
                        if plots:
                            plot_cfg = plots[0]
                        else:
                            plot_cfg = self.config_manager.get_config('plot') or {}

                        if target == 'xticks':
                            file_key = plot_cfg.get('x_file')
                        else:
                            file_key = plot_cfg.get('y_file')

                        if file_key:
                            map_name = f"{target}_data"
                            data_map = self.config_manager.current_config.setdefault(
                                map_name, {})
                            entry = data_map.setdefault(file_key, {})
                            entry[key] = coerce_value(value)
            else:
                self.config_manager.update_config(target, key, value)
        except Exception:
            try:
                self.config_manager.update_config(target, key, value)
            except Exception:
                pass

        # キャンバスのみ更新、プロット UI は再生成しない
        # 値を反映したら即座に再描画してプレビューを更新
        self.refresh_all()

    def nudge(self, dx, dy):
        """選択中の要素の位置を微調整（方向キーでの操作）"""
        try:
            target = self.main_window.editor_panel.element_var.get()
            if not target:
                return

            config = self.config_manager.get_config(target) or {}
            if isinstance(config, dict) and "x" in config and "y" in config:
                new_x = max(0, min(100, config["x"] + dx))
                new_y = max(0, min(100, config["y"] + dy))
                self.config_manager.update_config(target, 'x', new_x)
                self.config_manager.update_config(target, 'y', new_y)
                self.refresh_all()
                self.main_window.editor_panel.refresh_property_list()
        except Exception:
            pass

    # --- Undo / Redo / Reset ---
    def undo(self):
        """設定を1ステップ元に戻す"""
        if self.config_manager.undo():
            self.main_window.editor_panel._refresh_plots_ui()
            self.main_window.editor_panel.refresh_property_list()
            self.refresh_all()

    def redo(self):
        """設定を1ステップやり直す"""
        if self.config_manager.redo():
            self.main_window.editor_panel._refresh_plots_ui()
            self.main_window.editor_panel.refresh_property_list()
            self.refresh_all()

    def reset_to_default(self):
        """全設定をデフォルトにリセット"""
        if messagebox.askyesno("Reset", "全ての設定をデフォルトに戻しますか？"):
            self.config_manager.reset_to_default()
            self.main_window.editor_panel._refresh_plots_ui()
            self.main_window.editor_panel.refresh_property_list()
            self.refresh_all()

    # --- Zoom ---
    def zoom_reset(self):
        """ズームをリセットして元の表示に戻す"""
        self.main_window.canvas_handler.zoom_reset()

    def zoom_undo(self):
        """ズームを1ステップ元に戻す"""
        self.main_window.canvas_handler.zoom_undo()

    # --- Batch Export ---
    def batch_export_dialog(self):
        """複数CSVに現在のスタイルを適用してバッチエクスポート"""
        dlg = tk.Toplevel(self.root)
        dlg.title("Batch Export")
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(dlg, text="Select CSV files to export with current style:").pack(
            padx=10, pady=(10, 4), anchor=tk.W)

        listbox = tk.Listbox(dlg, selectmode=tk.MULTIPLE, width=60, height=10)
        listbox.pack(padx=10, pady=4, fill=tk.BOTH, expand=True)

        csv_files = []

        def add_files():
            paths = filedialog.askopenfilenames(
                filetypes=[("CSV Files", "*.csv"), ("All Files", "*")])
            for p in paths:
                if p not in csv_files:
                    csv_files.append(p)
                    listbox.insert(tk.END, os.path.basename(p))

        def do_batch():
            if not csv_files:
                messagebox.showwarning("No Files", "ファイルが選択されていません。")
                return
            out_dir = filedialog.askdirectory(title="出力フォルダを選択")
            if not out_dir:
                return

            try:
                dpi = int(dpi_var.get())
            except Exception:
                dpi = 300
            fmt = fmt_var.get()
            exported = 0
            errors = []
            for csv_path in csv_files:
                try:
                    dm = DataManager()
                    dm.load_csv(csv_path)
                    base = os.path.splitext(os.path.basename(csv_path))[0]
                    out_path = os.path.join(out_dir, f"{base}.{fmt}")

                    cfg = self.config_manager.get_config()
                    self.main_window.canvas_handler.update_plot(dm, cfg)
                    self.main_window.canvas_handler.save_image(
                        out_path, dpi=dpi)
                    exported += 1
                except Exception as e:
                    errors.append(f"{os.path.basename(csv_path)}: {e}")

            # Restore original plot
            self.refresh_all()

            msg = f"{exported} files exported."
            if errors:
                msg += f"\n\nErrors ({len(errors)}):\n" + "\n".join(errors[:5])
            messagebox.showinfo("Batch Export", msg)
            dlg.destroy()

        btn_row = tk.Frame(dlg)
        btn_row.pack(padx=10, pady=4, fill=tk.X)
        tk.Button(btn_row, text="Add Files...", command=add_files).pack(side=tk.LEFT)

        # Options
        opt_frame = tk.Frame(dlg)
        opt_frame.pack(padx=10, pady=4, fill=tk.X)
        tk.Label(opt_frame, text="DPI:").pack(side=tk.LEFT)
        dpi_var = tk.StringVar(value="300")
        tk.Entry(opt_frame, textvariable=dpi_var, width=6).pack(side=tk.LEFT, padx=4)
        tk.Label(opt_frame, text="Format:").pack(side=tk.LEFT, padx=(10, 0))
        fmt_var = tk.StringVar(value="png")
        ttk.Combobox(opt_frame, textvariable=fmt_var, state="readonly",
                      values=("png", "jpg", "svg", "pdf"), width=6).pack(side=tk.LEFT, padx=4)

        # Bottom buttons
        bottom = tk.Frame(dlg)
        bottom.pack(padx=10, pady=10, fill=tk.X)
        tk.Button(bottom, text="Cancel", command=dlg.destroy).pack(side=tk.RIGHT, padx=4)
        tk.Button(bottom, text="Export All", command=do_batch).pack(side=tk.RIGHT, padx=4)

    def show_column_info(self, event):
        """ダブルクリックでカラム一覧を表示"""
        if self.selected_filename:
            cols = self.data_manager.get_columns(self.selected_filename)
            info = "\n".join([f"・{c}" for c in cols])
            messagebox.showinfo(f"Columns: {self.selected_filename}", info)

    # --- ツールバーアクション ---
    def save_project(self):
        path = filedialog.asksaveasfilename(defaultextension=".graphite",
                                            filetypes=[("Graphite Project", "*.graphite"), ("JSON", "*.json")])
        if not path:
            return

        project = {
            "config": self.config_manager.get_config(),
            "files": list(self.data_manager.paths.values())
        }

        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(project, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Save Error", str(e))

    def load_project(self, path=None):
        """プロジェクトファイル(.graphite/.json)を読み込む。
        path を指定するとダイアログを開かずに読み込む。
        """
        if not path:
            path = filedialog.askopenfilename(
                filetypes=[("Graphite Project", "*.graphite"), ("JSON", "*.json")])
        if not path:
            return

        try:
            with open(path, 'r', encoding='utf-8') as f:
                proj = json.load(f)

            # 設定を読み込み（現在の設定に柔軟にマージ）
            # proj には古い形式や新形式が混在する可能性があるため
            # ConfigManager 側で統合処理を行う
            self.config_manager.merge_from_project(proj)

            # ファイルを読み込む（存在しないファイルはスキップ）
            files = proj.get("files", [])
            for p in files:
                if os.path.exists(p):
                    try:
                        self.data_manager.load_csv(p)
                    except Exception:
                        pass

            # UI 更新
            filenames = self.data_manager.get_all_filenames()
            self._update_data_ui(filenames)

            # 保存されていた plot 関連の選択を復元
            # 複数プロット（plots配列）の復元
            plots = self.config_manager.get_plots()
            if plots:
                # 複数プロットUIを再構築して設定を復元
                self.main_window.editor_panel._refresh_plots_ui()
            else:
                # 旧形式: plot設定からPlot 1を自動作成
                plot_cfg = self.config_manager.get_config('plot')
                if plot_cfg:
                    xf = plot_cfg.get('x_file', '')
                    yf = plot_cfg.get('y_file', '')
                    xcol = plot_cfg.get('x_col', '')
                    ycol = plot_cfg.get('y_col', [])
                    if isinstance(ycol, str):
                        ycol = [ycol] if ycol else []
                    elif not isinstance(ycol, list):
                        ycol = []

                    if xf or yf:
                        # 旧形式のplot設定をplots配列に変換
                        self.config_manager.add_plot(
                            x_file=xf, y_file=yf, x_col=xcol, y_col=ycol)
                        self.main_window.editor_panel._refresh_plots_ui()

            self.main_window.editor_panel.refresh_property_list()
            self.refresh_all()
        except Exception as e:
            tb = traceback.format_exc()
            try:
                with open('graphite_load_error.log', 'w', encoding='utf-8') as _log:
                    _log.write(tb)
            except Exception:
                pass
            messagebox.showerror(
                "Load Error", f"{str(e)}\n\nFull traceback written to graphite_load_error.log")

    def export_png(self):
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if path:
            self.main_window.canvas_handler.save_image(path)

    def export_dialog(self):
        """エクスポート設定ダイアログを表示して画像を保存する。
        解像度(DPI)、フォーマット、PNGでの透過、図サイズ、ジャーナルプリセットを選べる。
        """
        dlg = tk.Toplevel(self.root)
        dlg.title("Export Image")
        dlg.transient(self.root)
        dlg.grab_set()

        row = 0

        # Journal presets
        PRESETS = {
            "(custom)": {},
            "APS (3.375in single)": {"w": 3.375, "h": 2.5, "dpi": 600, "unit": "inch"},
            "APS (6.75in double)": {"w": 6.75, "h": 4.0, "dpi": 600, "unit": "inch"},
            "Nature (89mm single)": {"w": 89, "h": 60, "dpi": 300, "unit": "mm"},
            "Nature (183mm double)": {"w": 183, "h": 120, "dpi": 300, "unit": "mm"},
            "IEEE (3.5in single)": {"w": 3.5, "h": 2.5, "dpi": 300, "unit": "inch"},
            "IEEE (7.16in double)": {"w": 7.16, "h": 4.5, "dpi": 300, "unit": "inch"},
        }

        tk.Label(dlg, text="Preset:").grid(
            row=row, column=0, sticky=tk.W, padx=8, pady=4)
        preset_var = tk.StringVar(value="(custom)")
        preset_combo = ttk.Combobox(dlg, textvariable=preset_var, state="readonly",
                                     values=list(PRESETS.keys()), width=25)
        preset_combo.grid(row=row, column=1, columnspan=2, sticky=tk.W, padx=8, pady=4)
        row += 1

        # Figure size
        tk.Label(dlg, text="Width:").grid(
            row=row, column=0, sticky=tk.W, padx=8, pady=4)
        w_var = tk.StringVar(value="")
        w_entry = tk.Entry(dlg, textvariable=w_var, width=8)
        w_entry.grid(row=row, column=1, sticky=tk.W, padx=8, pady=4)

        tk.Label(dlg, text="Height:").grid(
            row=row, column=2, sticky=tk.W, padx=4, pady=4)
        h_var = tk.StringVar(value="")
        h_entry = tk.Entry(dlg, textvariable=h_var, width=8)
        h_entry.grid(row=row, column=3, sticky=tk.W, padx=4, pady=4)
        row += 1

        tk.Label(dlg, text="Unit:").grid(
            row=row, column=0, sticky=tk.W, padx=8, pady=4)
        unit_var = tk.StringVar(value="inch")
        unit_combo = ttk.Combobox(dlg, textvariable=unit_var, state="readonly",
                                   values=("inch", "cm", "mm"), width=6)
        unit_combo.grid(row=row, column=1, sticky=tk.W, padx=8, pady=4)
        row += 1

        def on_preset_change(*_):
            p = PRESETS.get(preset_var.get(), {})
            if p:
                u = p.get("unit", "inch")
                w_var.set(str(p["w"]))
                h_var.set(str(p["h"]))
                dpi_var.set(str(p["dpi"]))
                unit_var.set(u)
        preset_combo.bind("<<ComboboxSelected>>", on_preset_change)

        # DPI
        tk.Label(dlg, text="DPI:").grid(
            row=row, column=0, sticky=tk.W, padx=8, pady=4)
        dpi_var = tk.StringVar(value=str(300))
        dpi_entry = tk.Entry(dlg, textvariable=dpi_var, width=10)
        dpi_entry.grid(row=row, column=1, sticky=tk.W, padx=8, pady=4)
        row += 1

        # Format
        tk.Label(dlg, text="Format:").grid(
            row=row, column=0, sticky=tk.W, padx=8, pady=4)
        fmt_var = tk.StringVar(value="png")
        fmt_combo = ttk.Combobox(dlg, textvariable=fmt_var, state="readonly", values=(
            "png", "jpg", "svg", "pdf"), width=10)
        fmt_combo.grid(row=row, column=1, sticky=tk.W, padx=8, pady=4)
        row += 1

        # Transparency (PNG only)
        trans_var = tk.BooleanVar(value=False)
        trans_chk = tk.Checkbutton(
            dlg, text="Transparent (PNG only)", variable=trans_var)
        trans_chk.grid(row=row, column=0, columnspan=2,
                       sticky=tk.W, padx=8, pady=4)
        row += 1

        # Tight bbox option
        tight_var = tk.BooleanVar(value=False)
        tight_chk = tk.Checkbutton(dlg, text="Tight bbox", variable=tight_var)
        tight_chk.grid(row=row, column=0, columnspan=2,
                       sticky=tk.W, padx=8, pady=4)
        row += 1

        # Buttons
        def do_export():
            try:
                dpi = int(dpi_var.get())
            except Exception:
                messagebox.showerror("Invalid DPI", "DPI must be an integer")
                return

            # Apply figure size if specified
            fig = self.main_window.canvas_handler.fig
            w_str = w_var.get().strip()
            h_str = h_var.get().strip()
            if w_str and h_str:
                try:
                    w_val = float(w_str)
                    h_val = float(h_str)
                    unit = unit_var.get()
                    if unit == "cm":
                        w_val /= 2.54
                        h_val /= 2.54
                    elif unit == "mm":
                        w_val /= 25.4
                        h_val /= 25.4
                    fig.set_size_inches(w_val, h_val)
                except ValueError:
                    messagebox.showerror("Invalid Size", "Width/Height must be numbers")
                    return

            fmt = fmt_var.get()
            options = [(f"{fmt.upper()} Files", f"*.{fmt}"),
                       ("All Files", "*")]
            defext = f".{fmt}"
            path = filedialog.asksaveasfilename(
                defaultextension=defext, filetypes=options)
            if not path:
                return

            transparent = bool(trans_var.get()) if fmt == 'png' else False
            bbox = 'tight' if tight_var.get() else None
            try:
                self.main_window.canvas_handler.save_image(
                    path, dpi=dpi, transparent=transparent, bbox_inches=bbox)
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Export Error", str(e))

        btn_frame = tk.Frame(dlg)
        btn_frame.grid(row=row, column=0, columnspan=4, pady=10)
        tk.Button(btn_frame, text="Cancel", command=dlg.destroy).pack(
            side=tk.RIGHT, padx=6)
        tk.Button(btn_frame, text="Export", command=do_export).pack(
            side=tk.RIGHT, padx=6)

    def save_template(self):
        path = filedialog.asksaveasfilename(defaultextension=".json")
        if path:
            self.config_manager.save_template(path)

    def load_template(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if path:
            self.config_manager.load_template(path)
            self.refresh_all()
            self.main_window.editor_panel.refresh_property_list()

    def on_tree_select(self, event):
        """Treeviewのアイテム（ファイル名またはカラム名）が選択された時の処理"""
        tree = self.main_window.editor_panel.tree
        selection = tree.selection()
        if not selection:
            return

        item_id = selection[0]
        item_text = tree.item(item_id, "text")
        parent_id = tree.parent(item_id)

        if parent_id == "":
            # --- ファイル（親）がクリックされた場合 ---
            self.selected_filename = item_text
        else:
            # --- カラム（子）がクリックされた場合 ---
            filename = tree.item(parent_id, "text")
            self.selected_filename = filename

    def on_canvas_click(self, event):
        """プロット上をクリックすると、最も近い編集対象（title, xlabel, ylabel, plot, canvas）を選択する
        matplotlib イベントオブジェクトを受け取る。選択後、プロパティパネルを更新する。
        """
        try:
            fig = self.main_window.canvas_handler.fig
            cfg = self.config_manager.get_config()

            # クリック位置を図全体（figure）に対する相対位置に変換
            bbox = fig.bbox
            if bbox.width == 0 or bbox.height == 0:
                return
            fx = event.x / bbox.width
            fy = event.y / bbox.height

            # 各要素の位置（figure座標: 0-1）を取得
            candidates = {}
            for key in ["title", "xlabel", "ylabel"]:
                c = cfg.get(key, {})
                try:
                    cx = (c.get("x", 50) / 100)
                    cy = (c.get("y", 50) / 100)
                except Exception:
                    cx, cy = 0.5, 0.5
                candidates[key] = (cx, cy)

            # カスタムテキスト要素も候補に追加
            for k, v in cfg.items():
                if k.startswith("text_") and isinstance(v, dict):
                    try:
                        cx = v.get("x", 50) / 100
                        cy = v.get("y", 50) / 100
                        candidates[k] = (cx, cy)
                    except Exception:
                        pass

            # canvas の中心も候補にする
            candidates["canvas"] = (0.5, 0.5)

            # 距離最小の要素を選ぶ
            best = None
            best_d = 1e9
            for k, (cx, cy) in candidates.items():
                d = ((fx - cx) ** 2 + (fy - cy) ** 2) ** 0.5
                if d < best_d:
                    best_d = d
                    best = k

            # しきい値以下なら選択反映（大まかな閾値）
            if best is not None and best_d < 0.25:
                self.main_window.editor_panel.element_var.set(best)
                self.main_window.editor_panel.refresh_property_list()
                # redraw immediately so selection rectangle appears
                self.refresh_all()
        except Exception:
            pass
