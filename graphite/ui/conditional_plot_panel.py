"""
条件付きプロット用のUI設定パネル。

ユーザーが以下を選択できるGUIを提供する:
- X軸列
- Y軸列
- グループ化列（複数選択可）
- マーカー/色のスタイルマッピング
- マーカー塗りつぶし制御
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Callable

from graphite.core.conditional_data_manager import ConditionalDataManager


class ConditionalPlotPanel(tk.Frame):
    """条件付きプロットの設定を行うパネル。"""

    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, bg="#f0f0f0", **kwargs)
        self.controller = controller
        self.data_manager = ConditionalDataManager()
        self._current_plot_defs = []

        self._build_ui()

    def _build_ui(self):
        """UIを構築する。"""
        # --- ヘッダー ---
        hdr = tk.Frame(self, bg="#d0d0ff")
        hdr.pack(fill=tk.X, padx=2, pady=2)
        tk.Label(hdr, text="Conditional Plot", bg="#d0d0ff",
                 font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=4)

        # --- ファイル読み込みセクション ---
        file_frame = ttk.LabelFrame(self, text="データファイル", padding=4)
        file_frame.pack(fill=tk.X, padx=4, pady=2)

        self.file_label = ttk.Label(file_frame, text="未選択",
                                     width=30, anchor=tk.W)
        self.file_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Button(file_frame, text="CSV開く",
                    command=self._open_file).pack(side=tk.RIGHT, padx=2)

        # --- データプレビュー ---
        preview_frame = ttk.LabelFrame(self, text="データプレビュー", padding=4)
        preview_frame.pack(fill=tk.X, padx=4, pady=2)
        self.preview_label = ttk.Label(
            preview_frame, text="ファイルを読み込んでください", foreground="gray")
        self.preview_label.pack(anchor=tk.W)

        # --- 列の役割設定セクション ---
        role_frame = ttk.LabelFrame(self, text="列の役割", padding=4)
        role_frame.pack(fill=tk.X, padx=4, pady=2)

        # X軸
        row0 = tk.Frame(role_frame)
        row0.pack(fill=tk.X, pady=1)
        ttk.Label(row0, text="X軸:", width=10, anchor=tk.W).pack(side=tk.LEFT)
        self.x_var = tk.StringVar()
        self.x_combo = ttk.Combobox(row0, textvariable=self.x_var,
                                     state="readonly", width=25)
        self.x_combo.pack(side=tk.LEFT, padx=2)
        self.x_combo.bind("<<ComboboxSelected>>", self._on_x_changed)

        # Y軸
        row1 = tk.Frame(role_frame)
        row1.pack(fill=tk.X, pady=1)
        ttk.Label(row1, text="Y軸:", width=10, anchor=tk.W).pack(side=tk.LEFT)
        self.y_var = tk.StringVar()
        self.y_combo = ttk.Combobox(row1, textvariable=self.y_var,
                                     state="readonly", width=25)
        self.y_combo.pack(side=tk.LEFT, padx=2)

        # --- グループ化列セクション ---
        group_frame = ttk.LabelFrame(
            self, text="グループ化列（系列分け）", padding=4)
        group_frame.pack(fill=tk.BOTH, padx=4, pady=2)

        self.group_listbox = tk.Listbox(
            group_frame, selectmode=tk.MULTIPLE, height=4,
            exportselection=False
        )
        self.group_listbox.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        # --- X軸マッピングセクション ---
        mapping_frame = ttk.LabelFrame(self, text="X軸値の変換", padding=4)
        mapping_frame.pack(fill=tk.X, padx=4, pady=2)

        self.use_mapping_var = tk.BooleanVar(value=False)
        self.mapping_check = ttk.Checkbutton(
            mapping_frame,
            text="カテゴリカル値を数値に変換",
            variable=self.use_mapping_var,
        )
        self.mapping_check.pack(anchor=tk.W)

        self.mapping_label = ttk.Label(
            mapping_frame, text="", foreground="gray", wraplength=250)
        self.mapping_label.pack(anchor=tk.W, padx=15)

        # --- スタイルマッピングセクション ---
        style_frame = ttk.LabelFrame(self, text="スタイルマッピング", padding=4)
        style_frame.pack(fill=tk.X, padx=4, pady=2)

        # 色分け列
        row_c = tk.Frame(style_frame)
        row_c.pack(fill=tk.X, pady=1)
        ttk.Label(row_c, text="色分け列:", width=12,
                   anchor=tk.W).pack(side=tk.LEFT)
        self.color_col_var = tk.StringVar(value="(なし)")
        self.color_col_combo = ttk.Combobox(
            row_c, textvariable=self.color_col_var,
            state="readonly", width=20
        )
        self.color_col_combo.pack(side=tk.LEFT, padx=2)

        # マーカー分け列
        row_m = tk.Frame(style_frame)
        row_m.pack(fill=tk.X, pady=1)
        ttk.Label(row_m, text="マーカー分け列:", width=12,
                   anchor=tk.W).pack(side=tk.LEFT)
        self.marker_col_var = tk.StringVar(value="(なし)")
        self.marker_col_combo = ttk.Combobox(
            row_m, textvariable=self.marker_col_var,
            state="readonly", width=20
        )
        self.marker_col_combo.pack(side=tk.LEFT, padx=2)

        # マーカー塗りつぶし制御
        fill_frame = ttk.LabelFrame(self, text="マーカー塗りつぶし", padding=4)
        fill_frame.pack(fill=tk.X, padx=4, pady=2)

        self.fill_info_label = ttk.Label(
            fill_frame,
            text="マーカー分け列を選択すると\n値ごとの塗りつぶし設定ができます",
            foreground="gray", wraplength=250
        )
        self.fill_info_label.pack(anchor=tk.W)

        self.fill_controls_frame = tk.Frame(fill_frame)
        self.fill_controls_frame.pack(fill=tk.X)
        self._fill_vars = {}  # {value: StringVar} "full" or "none"

        self.marker_col_combo.bind(
            "<<ComboboxSelected>>", self._on_marker_col_changed)

        # --- 系列プレビュー ---
        series_frame = ttk.LabelFrame(self, text="生成される系列", padding=4)
        series_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

        self.series_text = tk.Text(
            series_frame, height=5, width=35, state=tk.DISABLED,
            font=("Consolas", 9), wrap=tk.WORD
        )
        self.series_text.pack(fill=tk.BOTH, expand=True)

        # --- ボタン ---
        btn_frame = tk.Frame(self, bg="#f0f0f0")
        btn_frame.pack(fill=tk.X, padx=4, pady=4)

        ttk.Button(btn_frame, text="プレビュー",
                    command=self._preview).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="プロット適用",
                    command=self._apply_plot).pack(side=tk.RIGHT, padx=2)

    def _open_file(self):
        """CSVファイルを開く。"""
        path = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not path:
            return

        try:
            self.data_manager.load_csv(path)
        except Exception as e:
            messagebox.showerror("読み込みエラー", str(e))
            return

        # ファイル名を表示
        import os
        self.file_label.config(text=os.path.basename(path))

        # データプレビュー
        summary = self.data_manager.get_data_summary()
        shape = summary.get("shape", (0, 0))
        num_cols = summary.get("numeric_columns", [])
        cat_cols = summary.get("categorical_columns", [])
        self.preview_label.config(
            text=f"{shape[0]}行 × {shape[1]}列\n"
                 f"数値列: {', '.join(num_cols[:5])}\n"
                 f"カテゴリカル列: {', '.join(cat_cols[:5])}",
            foreground="black"
        )

        self._update_column_lists()

        # DataManager にもCSVを読み込んでおく（既存パイプラインとの互換性）
        try:
            self.controller.data_manager.load_csv(path)
            filenames = self.controller.data_manager.get_all_filenames()
            self.controller._update_data_ui(filenames)
        except Exception:
            pass

    def _update_column_lists(self):
        """列リストをUIに反映する。"""
        all_cols = self.data_manager.all_columns
        numeric_cols = self.data_manager.numeric_columns

        # X軸: 全列から選択可能
        self.x_combo["values"] = all_cols
        if all_cols:
            self.x_var.set(all_cols[0])

        # Y軸: 数値列を推奨（全列も表示）
        self.y_combo["values"] = numeric_cols if numeric_cols else all_cols
        if numeric_cols:
            self.y_var.set(numeric_cols[0])

        # グループ化列
        self.group_listbox.delete(0, tk.END)
        for col in all_cols:
            self.group_listbox.insert(tk.END, col)

        # スタイルマッピング列
        none_plus = ["(なし)"] + all_cols
        self.color_col_combo["values"] = none_plus
        self.marker_col_combo["values"] = none_plus

        # X軸のマッピング推測
        self._on_x_changed()

    def _on_x_changed(self, event=None):
        """X軸列が変更されたときの処理。"""
        x_col = self.x_var.get()
        if not x_col:
            return

        # マッピング推測
        mapping = self.data_manager.suggest_x_mapping(x_col)
        if mapping:
            display = ", ".join(f"{k}→{v}" for k, v in mapping.items())
            self.mapping_label.config(text=f"推測: {display}")
            self.use_mapping_var.set(True)
        else:
            self.mapping_label.config(text="（自動変換なし）")
            self.use_mapping_var.set(False)

    def _on_marker_col_changed(self, event=None):
        """マーカー分け列が変更されたときに塗りつぶし制御UIを更新。"""
        # 既存UIをクリア
        for w in self.fill_controls_frame.winfo_children():
            w.destroy()
        self._fill_vars.clear()

        marker_col = self.marker_col_var.get()
        if marker_col == "(なし)":
            self.fill_info_label.config(
                text="マーカー分け列を選択すると\n値ごとの塗りつぶし設定ができます")
            return

        values = self.data_manager.get_unique_values(marker_col)
        if not values:
            return

        self.fill_info_label.config(text="各値の塗りつぶし:")

        for val in values:
            row = tk.Frame(self.fill_controls_frame)
            row.pack(fill=tk.X, pady=1)
            ttk.Label(row, text=str(val), width=12,
                       anchor=tk.W).pack(side=tk.LEFT)
            var = tk.StringVar(value="full")
            self._fill_vars[val] = var
            cb = ttk.Combobox(row, textvariable=var, state="readonly",
                               values=["full", "none"], width=8)
            cb.pack(side=tk.LEFT, padx=2)

    def _get_selected_groups(self) -> list:
        """選択中のグループ化列を返す。"""
        indices = self.group_listbox.curselection()
        return [self.group_listbox.get(i) for i in indices]

    def _build_plot_config(self) -> Optional[list]:
        """
        現在の設定からプロット定義リストを生成する。

        Returns
        -------
        list[dict] or None
        """
        x_col = self.x_var.get()
        y_col = self.y_var.get()

        if not x_col or not y_col:
            messagebox.showwarning("設定不足", "X軸とY軸を選択してください。")
            return None

        group_cols = self._get_selected_groups()
        # X軸・Y軸に選んだ列はグループ化から除外
        group_cols = [c for c in group_cols if c != x_col and c != y_col]

        # マッピング
        x_mapping = None
        if self.use_mapping_var.get():
            x_mapping = self.data_manager.suggest_x_mapping(x_col)

        # スタイルマッピング
        color_col = self.color_col_var.get()
        marker_col = self.marker_col_var.get()
        if color_col == "(なし)":
            color_col = None
        if marker_col == "(なし)":
            marker_col = None

        # マーカー塗りつぶしマップ
        marker_fill_map = {}
        if marker_col and self._fill_vars:
            for val, var in self._fill_vars.items():
                marker_fill_map[val] = var.get()

        # プロット定義を生成
        plot_defs = self.data_manager.generate_plot_definitions(
            x_column=x_col,
            y_column=y_col,
            group_columns=group_cols,
            x_mapping=x_mapping,
            color_column=color_col,
            marker_column=marker_col,
            marker_fill_map=marker_fill_map,
        )

        if not plot_defs:
            messagebox.showinfo("データなし", "該当するデータがありません。")
            return None

        return plot_defs

    def _preview(self):
        """設定のプレビュー（系列リストをテキスト表示）。"""
        plot_defs = self._build_plot_config()
        if not plot_defs:
            return

        self._current_plot_defs = plot_defs

        self.series_text.config(state=tk.NORMAL)
        self.series_text.delete("1.0", tk.END)

        self.series_text.insert(tk.END, f"系列数: {len(plot_defs)}\n\n")
        for i, pd_item in enumerate(plot_defs):
            n_points = len(pd_item.get("x_data", []))
            label = pd_item.get("label", "")
            marker = pd_item.get("marker", "o")
            mfc = pd_item.get("marker_facecolor", "auto")
            fill_str = "●" if mfc != "none" else "○"
            self.series_text.insert(
                tk.END,
                f"[{i+1}] {fill_str} {label} ({n_points}点, {marker})\n"
            )

        self.series_text.config(state=tk.DISABLED)

        # キャンバスにもプレビュー描画
        self._draw_conditional_plot(plot_defs)

    def _apply_plot(self):
        """プロットを適用し、各系列を通常プロットUIに登録する。"""
        plot_defs = self._build_plot_config()
        if not plot_defs:
            return

        self._current_plot_defs = plot_defs

        # --- 既存の条件付きプロットを削除 ---
        plots = self.controller.config_manager.get_plots()
        # 逆順で削除（インデックスずれ防止）
        for i in range(len(plots) - 1, -1, -1):
            if plots[i].get('is_conditional', False):
                self.controller.config_manager.remove_plot(i)

        # --- 各系列を config_manager.plots[] に登録 ---
        for pd_item in plot_defs:
            idx = self.controller.config_manager.add_plot()
            plot = self.controller.config_manager.get_plot(idx)
            if plot is None:
                continue
            # 条件付きプロットフラグ
            plot['is_conditional'] = True
            # インラインデータ
            plot['x_data'] = pd_item.get('x_data', [])
            plot['y_data'] = pd_item.get('y_data', [])
            # スタイル情報
            plot['label'] = pd_item.get('label', '')
            plot['color'] = pd_item.get('color', '#1f77b4')
            plot['width'] = pd_item.get('width', 1.5)
            plot['linestyle'] = pd_item.get('linestyle', '-')
            plot['marker'] = pd_item.get('marker', 'o')
            plot['marker_size'] = pd_item.get('marker_size', 8)
            plot['marker_facecolor'] = pd_item.get('marker_facecolor', 'auto')
            plot['marker_edgecolor'] = pd_item.get('marker_edgecolor', 'auto')
            plot['marker_every'] = pd_item.get('marker_every', None)
            plot['fill_alpha'] = pd_item.get('fill_alpha', 0.0)
            plot['group_values'] = pd_item.get('group_values', {})
            plot['is_locked'] = True  # 初期状態はロック

        # conditional_plots をクリア（通常のplotsパイプラインで描画）
        config = self.controller.config_manager.get_config()
        config.pop('conditional_plots', None)

        # 系列テキストも更新
        self._update_series_text(plot_defs)

        # 通常プロットタブに切り替え & UI更新
        try:
            editor_panel = self.controller.main_window.editor_panel
            editor_panel._refresh_plots_ui()
            editor_panel.mode_notebook.select(0)  # 通常プロットタブ
        except Exception:
            pass

        # 再描画
        self.controller.refresh_all()

    def _update_series_text(self, plot_defs):
        """系列テキストを更新する。"""
        self.series_text.config(state=tk.NORMAL)
        self.series_text.delete("1.0", tk.END)

        self.series_text.insert(tk.END, f"系列数: {len(plot_defs)}\n\n")
        for i, pd_item in enumerate(plot_defs):
            n_points = len(pd_item.get("x_data", []))
            label = pd_item.get("label", "")
            marker = pd_item.get("marker", "o")
            mfc = pd_item.get("marker_facecolor", "auto")
            fill_str = "●" if mfc != "none" else "○"
            self.series_text.insert(
                tk.END,
                f"[{i+1}] {fill_str} {label} ({n_points}点, {marker})\n"
            )

        self.series_text.config(state=tk.DISABLED)

    def _draw_conditional_plot(self, plot_defs):
        """条件付きプロットをキャンバスに描画する。"""
        try:
            canvas_handler = self.controller.main_window.canvas_handler
            config = self.controller.config_manager.get_config()

            # conditional_plots をconfigに設定
            config["conditional_plots"] = plot_defs

            # X軸・Y軸ラベルの設定
            x_col = self.x_var.get()
            y_col = self.y_var.get()

            # X軸ラベル: マッピングがある場合は元の列名を使用
            x_label = x_col
            if self.use_mapping_var.get():
                mapping = self.data_manager.suggest_x_mapping(x_col)
                if mapping:
                    # "Focal Length" のような列名をそのまま使用
                    x_label = x_col

            config.setdefault("xlabel", {})["text"] = x_label
            config.setdefault("ylabel", {})["text"] = y_col

            canvas_handler.update_plot(
                self.controller.data_manager, config)
        except Exception as e:
            messagebox.showerror("描画エラー", str(e))

    def get_current_plot_defs(self) -> list:
        """現在生成されているプロット定義を返す。"""
        return self._current_plot_defs
