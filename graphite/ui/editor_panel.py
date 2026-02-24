import tkinter as tk
from tkinter import ttk, colorchooser
import tkinter.messagebox as messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from graphite.ui.conditional_plot_panel import ConditionalPlotPanel


class PlotUI(tk.Frame):
    """UI for a single plot definition"""

    def __init__(self, parent, controller, plot_index):
        super().__init__(parent, bg="#f0f0f0", relief=tk.RAISED, borderwidth=1)
        self.controller = controller
        self.plot_index = plot_index
        self.is_locked = False  # Track if this plot is locked/confirmed
        self._restoring = False  # Guard flag to prevent spurious events during UI restore
        self._is_conditional = False  # 条件付きプロットかどうか

        # Header with plot number and delete button
        hdr = tk.Frame(self, bg="#e0e0e0")
        hdr.pack(fill=tk.X, padx=4, pady=(4, 2))
        self.header_label = tk.Label(hdr, text=f"Plot {plot_index+1}", bg="#e0e0e0",
                 font=("Arial", 10, "bold"))
        self.header_label.pack(side=tk.LEFT)

        # Color button for this plot
        self.color_btn = tk.Button(
            hdr, text="Color", width=6, command=self._on_color_pick)
        self.color_btn.pack(side=tk.RIGHT, padx=2)

        # Confirm/Edit button
        self.lock_btn = tk.Button(
            hdr, text="Confirm", width=8, command=self._toggle_lock, bg="#90EE90")
        self.lock_btn.pack(side=tk.RIGHT, padx=2)

        tk.Button(hdr, text="Remove", command=self._on_remove).pack(
            side=tk.RIGHT, padx=2)

        # Plot settings
        settings = tk.Frame(self, bg="#f0f0f0")
        settings.pack(fill=tk.X, padx=4, pady=4)

        # X File and X Col row
        self.row1 = tk.Frame(settings, bg="#f0f0f0")
        self.row1.pack(fill=tk.X, pady=2)
        tk.Label(self.row1, text="X File:", bg="#f0f0f0",
                 width=10, anchor='w').pack(side=tk.LEFT)
        self.x_file_combo = ttk.Combobox(self.row1, state='readonly', width=25)
        self.x_file_combo.pack(side=tk.LEFT, padx=4)
        self.x_file_combo.bind('<<ComboboxSelected>>', self._on_x_file_change)

        tk.Label(self.row1, text="X Col:", bg="#f0f0f0",
                 width=8, anchor='w').pack(side=tk.LEFT)
        self.x_col_combo = ttk.Combobox(self.row1, state='readonly', width=15)
        self.x_col_combo.pack(side=tk.LEFT, padx=4)
        self.x_col_combo.bind('<<ComboboxSelected>>', self._on_plot_change)

        # Y File and Y Col(s) row
        self.row2 = tk.Frame(settings, bg="#f0f0f0")
        self.row2.pack(fill=tk.X, pady=2)
        tk.Label(self.row2, text="Y File:", bg="#f0f0f0",
                 width=10, anchor='w').pack(side=tk.LEFT)
        self.y_file_combo = ttk.Combobox(self.row2, state='readonly', width=25)
        self.y_file_combo.pack(side=tk.LEFT, padx=4)
        self.y_file_combo.bind('<<ComboboxSelected>>', self._on_y_file_change)

        # Y Cols in same row
        self.row2b = tk.Frame(settings, bg="#f0f0f0")
        self.row2b.pack(fill=tk.BOTH, expand=True, pady=2)
        tk.Label(self.row2b, text="Y Col(s):", bg="#f0f0f0",
                 width=10, anchor='w').pack(side=tk.LEFT)

        y_col_frame = tk.Frame(self.row2b, bg="#f0f0f0",
                               relief=tk.SUNKEN, borderwidth=1)
        y_col_frame.pack(side=tk.LEFT, padx=4, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(y_col_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.y_col_listbox = tk.Listbox(
            y_col_frame, selectmode='extended', yscrollcommand=scrollbar.set,
            height=2, exportselection=False)
        self.y_col_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.y_col_listbox.yview)

        self.y_col_listbox.bind('<<ListboxSelect>>', self._on_plot_change)

        # Conditional plot info row (hidden by default)
        self.cond_info_frame = tk.Frame(settings, bg="#e8e8ff")
        self.cond_info_label = tk.Label(
            self.cond_info_frame, text="", bg="#e8e8ff",
            font=("Arial", 8), fg="#333366", anchor='w', wraplength=350)
        self.cond_info_label.pack(fill=tk.X, padx=4)

        # Plot name (label) row
        row3 = tk.Frame(settings, bg="#f0f0f0")
        row3.pack(fill=tk.X, pady=2)
        tk.Label(row3, text="Name:", bg="#f0f0f0",
                 width=10, anchor='w').pack(side=tk.LEFT)
        self.label_entry = tk.Entry(row3, width=30)
        self.label_entry.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        self.label_entry.bind('<Return>', self._on_label_change)
        self.label_entry.bind('<FocusOut>', self._on_label_change)

        # Width / Linestyle / Marker row
        row4 = tk.Frame(settings, bg="#f0f0f0")
        row4.pack(fill=tk.X, pady=2)

        tk.Label(row4, text="Width:", bg="#f0f0f0",
                 width=6, anchor='w').pack(side=tk.LEFT)
        self.width_entry = tk.Entry(row4, width=5)
        self.width_entry.insert(0, "2.0")
        self.width_entry.pack(side=tk.LEFT, padx=(0, 8))
        self.width_entry.bind('<Return>', self._on_style_change)
        self.width_entry.bind('<FocusOut>', self._on_style_change)

        tk.Label(row4, text="Style:", bg="#f0f0f0",
                 width=5, anchor='w').pack(side=tk.LEFT)
        self.linestyle_combo = ttk.Combobox(
            row4, state='readonly', width=8,
            values=['-', '--', '-.', ':', 'None'])
        self.linestyle_combo.set('-')
        self.linestyle_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.linestyle_combo.bind('<<ComboboxSelected>>', self._on_style_change)

        tk.Label(row4, text="Marker:", bg="#f0f0f0",
                 width=6, anchor='w').pack(side=tk.LEFT)
        self.marker_combo = ttk.Combobox(
            row4, state='readonly', width=6,
            values=['None', 'o', 's', '^', 'D', 'v', '<', '>', 'p', '*', '+', 'x'])
        self.marker_combo.set('None')
        self.marker_combo.pack(side=tk.LEFT)
        self.marker_combo.bind('<<ComboboxSelected>>', self._on_style_change)

        # Row 5: Marker details (size, facecolor, edgecolor, every)
        row5 = tk.Frame(settings, bg="#f0f0f0")
        row5.pack(fill=tk.X, pady=2)

        tk.Label(row5, text="MkSize:", bg="#f0f0f0",
                 width=7, anchor='w').pack(side=tk.LEFT)
        self.msize_entry = tk.Entry(row5, width=4)
        self.msize_entry.insert(0, "6")
        self.msize_entry.pack(side=tk.LEFT, padx=(0, 4))
        self.msize_entry.bind('<Return>', self._on_style_change)
        self.msize_entry.bind('<FocusOut>', self._on_style_change)

        tk.Label(row5, text="Every:", bg="#f0f0f0",
                 width=5, anchor='w').pack(side=tk.LEFT)
        self.mevery_entry = tk.Entry(row5, width=4)
        self.mevery_entry.pack(side=tk.LEFT, padx=(0, 4))
        self.mevery_entry.bind('<Return>', self._on_style_change)
        self.mevery_entry.bind('<FocusOut>', self._on_style_change)

        self.mface_btn = tk.Button(row5, text="Face", width=5,
                                   command=self._on_mface_pick, bg="#ffffff")
        self.mface_btn.pack(side=tk.LEFT, padx=2)

        self.medge_btn = tk.Button(row5, text="Edge", width=5,
                                   command=self._on_medge_pick, bg="#ffffff")
        self.medge_btn.pack(side=tk.LEFT, padx=2)

        # Marker face/edge color state
        self._mface_color = "auto"
        self._medge_color = "auto"

        # Row 6: Fill alpha (area under curve)
        row6 = tk.Frame(settings, bg="#f0f0f0")
        row6.pack(fill=tk.X, pady=2)
        tk.Label(row6, text="Fill Alpha:", bg="#f0f0f0",
                 width=10, anchor='w').pack(side=tk.LEFT)
        self.fill_alpha_entry = tk.Entry(row6, width=5)
        self.fill_alpha_entry.insert(0, "0.0")
        self.fill_alpha_entry.pack(side=tk.LEFT, padx=4)
        self.fill_alpha_entry.bind('<Return>', self._on_style_change)
        self.fill_alpha_entry.bind('<FocusOut>', self._on_style_change)

    def set_conditional_mode(self, is_conditional, group_values=None):
        """条件付きプロットモードを設定する。
        
        ファイル/列選択UIを非表示にし、条件情報を表示する。
        
        Args:
            is_conditional: True=条件付きプロット
            group_values: グループ値の辞書 ({列名: 値, ...})
        """
        self._is_conditional = is_conditional
        if is_conditional:
            # ヘッダーラベルを更新
            self.header_label.config(
                text=f"Plot {self.plot_index+1} [条件付き]")
            # ファイル/列選択を非表示
            self.row1.pack_forget()
            self.row2.pack_forget()
            self.row2b.pack_forget()
            # 条件情報を表示
            info_parts = []
            if group_values:
                for k, v in group_values.items():
                    info_parts.append(f"{k}={v}")
            info_text = "条件: " + ", ".join(info_parts) if info_parts else "条件付きプロット"
            self.cond_info_label.config(text=info_text)
            self.cond_info_frame.pack(fill=tk.X, pady=2, before=self.label_entry.master)
        else:
            # 通常モード
            self.cond_info_frame.pack_forget()

    def _on_label_change(self, event=None):
        """Plot name/label changed"""
        if self._restoring or self.is_locked:
            return
        label = self.label_entry.get()
        self.controller.config_manager.update_plot(
            self.plot_index, 'label', label)
        self.controller.refresh_all()

    def _on_style_change(self, event=None):
        """Width / linestyle / marker / marker details changed"""
        if self._restoring or self.is_locked:
            return
        try:
            w = float(self.width_entry.get())
        except (ValueError, TypeError):
            w = 2.0
        ls = self.linestyle_combo.get() or '-'
        mk = self.marker_combo.get() or 'None'
        try:
            msize = float(self.msize_entry.get()) if self.msize_entry.get() else 6
        except (ValueError, TypeError):
            msize = 6
        try:
            mevery = int(self.mevery_entry.get()) if self.mevery_entry.get() else None
        except (ValueError, TypeError):
            mevery = None
        try:
            falpha = float(self.fill_alpha_entry.get()) if self.fill_alpha_entry.get() else 0.0
        except (ValueError, TypeError):
            falpha = 0.0

        self.controller.config_manager.update_plot(self.plot_index, 'width', w)
        self.controller.config_manager.update_plot(self.plot_index, 'linestyle', ls)
        self.controller.config_manager.update_plot(self.plot_index, 'marker', mk)
        self.controller.config_manager.update_plot(self.plot_index, 'marker_size', msize)
        self.controller.config_manager.update_plot(self.plot_index, 'marker_facecolor', self._mface_color)
        self.controller.config_manager.update_plot(self.plot_index, 'marker_edgecolor', self._medge_color)
        self.controller.config_manager.update_plot(self.plot_index, 'marker_every', mevery)
        self.controller.config_manager.update_plot(self.plot_index, 'fill_alpha', falpha)
        self.controller.refresh_all()

    def _on_mface_pick(self):
        """マーカー塗りつぶし色の選択"""
        if self.is_locked:
            return
        col = colorchooser.askcolor(title="Marker Face Color")[1]
        if col:
            self._mface_color = col
            self.mface_btn.config(bg=col)
            self._on_style_change()

    def _on_medge_pick(self):
        """マーカーエッジ色の選択"""
        if self.is_locked:
            return
        col = colorchooser.askcolor(title="Marker Edge Color")[1]
        if col:
            self._medge_color = col
            self.medge_btn.config(bg=col)
            self._on_style_change()

    def _on_x_file_change(self, event=None):
        """X file changed"""
        self.controller.on_plot_x_file_change(
            self.plot_index, self.x_file_combo.get())

    def _on_y_file_change(self, event=None):
        """Y file changed"""
        self.controller.on_plot_y_file_change(
            self.plot_index, self.y_file_combo.get())

    def _on_plot_change(self, event=None):
        """X col or Y col changed"""
        if self._restoring or self.is_locked:
            return
        x_col = self.x_col_combo.get()
        y_col_indices = self.y_col_listbox.curselection()
        y_cols = [self.y_col_listbox.get(i) for i in y_col_indices]

        self.controller.on_plot_change(self.plot_index, x_col, y_cols)

    def _on_remove(self):
        """Remove this plot"""
        if messagebox.askyesno("Confirm", f"Remove Plot {self.plot_index+1}?"):
            self.controller.on_plot_remove(self.plot_index)

    def _toggle_lock(self):
        """Toggle lock/confirm state of this plot"""
        self.is_locked = not self.is_locked
        self._update_lock_ui()

        # Save lock state to config
        self.controller.config_manager.update_plot(
            self.plot_index, 'is_locked', self.is_locked)

    def _update_lock_ui(self):
        """ロック状態に応じてUIウィジェットの状態を更新"""
        if self.is_locked:
            self.lock_btn.config(text="Edit", bg="#FFB6C1")
            if not self._is_conditional:
                self.x_file_combo.config(state='disabled')
                self.x_col_combo.config(state='disabled')
                self.y_file_combo.config(state='disabled')
            self.label_entry.config(state='disabled')
            self.width_entry.config(state='disabled')
            self.linestyle_combo.config(state='disabled')
            self.marker_combo.config(state='disabled')
            self.msize_entry.config(state='disabled')
            self.mevery_entry.config(state='disabled')
            self.fill_alpha_entry.config(state='disabled')
        else:
            self.lock_btn.config(text="Confirm", bg="#90EE90")
            if not self._is_conditional:
                self.x_file_combo.config(state='readonly')
                self.x_col_combo.config(state='readonly')
                self.y_file_combo.config(state='readonly')
            self.label_entry.config(state='normal')
            self.width_entry.config(state='normal')
            self.linestyle_combo.config(state='readonly')
            self.marker_combo.config(state='readonly')
            self.msize_entry.config(state='normal')
            self.mevery_entry.config(state='normal')
            self.fill_alpha_entry.config(state='normal')
        # y_col_listbox: 条件付きプロットでは非表示なのでスキップ
        if not self._is_conditional:
            self.y_col_listbox.config(state='normal')

    def _on_color_pick(self):
        """Pick color for this plot"""
        plot_def = self.controller.config_manager.get_plot(self.plot_index)
        if plot_def:
            current_color = plot_def.get("color", "#1f77b4")
            color = colorchooser.askcolor(initialcolor=current_color)[1]
            if color:
                self.controller.config_manager.update_plot(
                    self.plot_index, "color", color)
                self.color_btn.config(bg=color)
                self.controller.refresh_all()

    def set_x_files(self, files):
        """Update X file combo values"""
        self.x_file_combo['values'] = files

    def set_x_columns(self, cols):
        """Update X col combo values"""
        self.x_col_combo['values'] = cols
        # Don't clear current value - just update available options

    def set_y_files(self, files):
        """Update Y file combo values"""
        self.y_file_combo['values'] = files

    def set_y_columns(self, cols):
        """Update Y col listbox"""
        self._restoring = True
        try:
            self.y_col_listbox.delete(0, tk.END)
            for col in cols:
                self.y_col_listbox.insert(tk.END, col)
        finally:
            self._restoring = False

    def set_values(self, x_file, x_col, y_file, y_cols, is_locked=False,
                    label="", width=2.0, linestyle='-', marker='None',
                    marker_size=6, marker_facecolor="auto", marker_edgecolor="auto",
                    marker_every=None, fill_alpha=0.0):
        """Set current plot definition values"""
        self._restoring = True
        try:
            self.is_locked = is_locked

            try:
                self.x_file_combo.set(x_file or "")
            except:
                pass
            try:
                self.x_col_combo.set(x_col or "")
            except:
                pass
            try:
                self.y_file_combo.set(y_file or "")
            except:
                pass

            # Set label
            self.label_entry.delete(0, tk.END)
            if label:
                self.label_entry.insert(0, label)

            # Set width / linestyle / marker
            self.width_entry.delete(0, tk.END)
            self.width_entry.insert(0, str(width))
            self.linestyle_combo.set(linestyle or '-')
            self.marker_combo.set(marker or 'None')

            # Set marker details
            self.msize_entry.delete(0, tk.END)
            self.msize_entry.insert(0, str(marker_size))
            self.mevery_entry.delete(0, tk.END)
            if marker_every is not None:
                self.mevery_entry.insert(0, str(marker_every))
            self._mface_color = marker_facecolor or "auto"
            self._medge_color = marker_edgecolor or "auto"
            if self._mface_color != "auto":
                try:
                    self.mface_btn.config(bg=self._mface_color)
                except Exception:
                    pass
            if self._medge_color != "auto":
                try:
                    self.medge_btn.config(bg=self._medge_color)
                except Exception:
                    pass

            # Set fill alpha
            self.fill_alpha_entry.delete(0, tk.END)
            self.fill_alpha_entry.insert(0, str(fill_alpha))

            # Set Y columns selection
            self.y_col_listbox.selection_clear(0, tk.END)
            if y_cols:
                for col in y_cols:
                    try:
                        idx = list(self.y_col_listbox.get(0, tk.END)).index(col)
                        self.y_col_listbox.selection_set(idx)
                    except (ValueError, tk.TclError):
                        pass
        finally:
            self._restoring = False

        self._update_lock_ui()


class EditorPanel(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#eeeeee")
        self.controller = controller
        self.plot_uis = {}  # {plot_index: PlotUI}

        # ===== Mode Tabs (Normal / Conditional) =====
        self.mode_notebook = ttk.Notebook(self)
        self.mode_notebook.pack(fill=tk.BOTH, expand=True)

        # --- Tab 1: Normal Plot Mode ---
        self.normal_tab = tk.Frame(self.mode_notebook, bg="#eeeeee")
        self.mode_notebook.add(self.normal_tab, text="通常プロット")

        # --- Tab 2: Conditional Plot Mode ---
        self.conditional_tab = tk.Frame(self.mode_notebook, bg="#eeeeee")
        self.mode_notebook.add(self.conditional_tab, text="条件付きプロット")

        # ConditionalPlotPanel を条件付きタブに配置
        self.conditional_panel = ConditionalPlotPanel(
            self.conditional_tab, controller)
        self.conditional_panel.pack(fill=tk.BOTH, expand=True)

        # ===== Normal Tab Content =====
        # Plots Manager Section
        plots_label = tk.Label(
            self.normal_tab, text="Plots", bg="#dddddd", font=("Arial", 10, "bold"))
        plots_label.pack(fill=tk.X, padx=4, pady=(4, 0))

        # Button to add new plot
        btn_frame = tk.Frame(self.normal_tab, bg="#f8f8f8")
        btn_frame.pack(fill=tk.X, padx=4, pady=4)
        tk.Button(btn_frame, text="+ Add Plot",
                  command=self._add_plot).pack(side=tk.LEFT)

        # Scrollable frame for plots
        self.plots_canvas = tk.Canvas(self.normal_tab, bg="#f8f8f8", highlightthickness=0)
        plots_scrollbar = ttk.Scrollbar(
            self.normal_tab, orient=tk.VERTICAL, command=self.plots_canvas.yview)
        self.plots_frame = tk.Frame(self.plots_canvas, bg="#f8f8f8")

        self.plots_frame.bind(
            "<Configure>",
            lambda e: self.plots_canvas.configure(
                scrollregion=self.plots_canvas.bbox("all"))
        )

        self.plots_canvas.create_window(
            (0, 0), window=self.plots_frame, anchor="nw")
        self.plots_canvas.configure(yscrollcommand=plots_scrollbar.set)

        self.plots_canvas.pack(side=tk.LEFT, fill=tk.BOTH,
                               expand=True, padx=4, pady=4)
        plots_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # ===== File/Column Browser Section =====
        browser_label = tk.Label(
            self.normal_tab, text="File & Column Browser", bg="#dddddd", font=("Arial", 10, "bold"))
        browser_label.pack(fill=tk.X, padx=4, pady=(4, 0))

        # Treeview for files/columns
        self.tree = ttk.Treeview(self.normal_tab, height=6)
        self.tree.pack(fill=tk.BOTH, expand=False, padx=4, pady=4)
        self.tree.bind('<<TreeviewSelect>>', self.controller.on_tree_select)
        # hover preview state
        self._preview_win = None
        self._preview_item = None
        self.tree.bind('<Motion>', self._on_tree_motion)
        self.tree.bind('<Leave>', lambda e: self._hide_preview())

        # Properties area
        prop_label = tk.Label(self.normal_tab, text="Properties", bg="#dddddd")
        prop_label.pack(fill=tk.X, padx=4)
        self.prop_frame = tk.Frame(self.normal_tab, bg="#ffffff")
        self.prop_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Header: element selector
        self.hdr = tk.Frame(self.prop_frame, bg="#ffffff")
        self.hdr.pack(fill=tk.X)
        tk.Label(self.hdr, text="Element:", bg="#ffffff").pack(side=tk.LEFT)
        self.element_var = tk.StringVar(value='title')
        self.elem_menu = ttk.Combobox(
            self.hdr, textvariable=self.element_var, state='readonly')
        self.elem_menu.pack(side=tk.LEFT, padx=4)
        self.elem_menu.bind('<<ComboboxSelected>>',
                            lambda e: self.refresh_property_list())
        # Defaults Menubutton (populated in refresh_property_list)
        self.defaults_mb = tk.Menubutton(
            self.hdr, text='Defaults', relief=tk.RAISED)
        self.defaults_menu = tk.Menu(self.defaults_mb, tearoff=0)
        self.defaults_mb.config(menu=self.defaults_menu)
        self.defaults_mb.pack(side=tk.LEFT, padx=6)

        # Buttons: Add / Delete
        self.btn_fr = tk.Frame(self.prop_frame, bg="#ffffff")
        self.btn_fr.pack(fill=tk.X, pady=4)
        tk.Button(self.btn_fr, text="Add Element",
                  command=self._add_element_dialog).pack(side=tk.LEFT)
        tk.Button(self.btn_fr, text="Delete", command=self._remove_selected_element).pack(
            side=tk.LEFT, padx=(6, 0))

        # Bind Delete key to removal
        try:
            self.bind_all(
                '<Delete>', lambda e: self._remove_selected_element())
        except Exception:
            pass

        # initialize
        self.refresh_property_list()
        self._refresh_plots_ui()

    def _add_plot(self):
        """Add a new plot definition"""
        idx = self.controller.config_manager.add_plot()
        self._refresh_plots_ui()
        self.controller.refresh_all()

    def _refresh_plots_ui(self):
        """Refresh plots UI from config"""
        # Clear existing plot UIs
        for widget in self.plots_frame.winfo_children():
            widget.destroy()
        self.plot_uis.clear()

        # Create UI for each plot
        plots = self.controller.config_manager.get_plots()
        for idx, plot_def in enumerate(plots):
            plot_ui = PlotUI(self.plots_frame, self.controller, idx)
            plot_ui.pack(fill=tk.X, pady=2)
            self.plot_uis[idx] = plot_ui

            # Set available files
            files = self.controller.data_manager.get_all_filenames()
            plot_ui.set_x_files(files)
            plot_ui.set_y_files(files)

            # Set X and Y column options based on selected files
            x_file = plot_def.get('x_file', '')
            y_file = plot_def.get('y_file', '')

            if x_file:
                x_cols = self.controller.data_manager.get_columns(x_file)
                plot_ui.set_x_columns(x_cols)

            if y_file:
                y_cols = self.controller.data_manager.get_columns(y_file)
                plot_ui.set_y_columns(y_cols)

            # Set current values
            plot_ui.set_values(
                x_file,
                plot_def.get('x_col', ''),
                y_file,
                plot_def.get('y_col', []),
                plot_def.get('is_locked', False),
                plot_def.get('label', ''),
                plot_def.get('width', 2.0),
                plot_def.get('linestyle', '-'),
                plot_def.get('marker', 'None'),
                plot_def.get('marker_size', 6),
                plot_def.get('marker_facecolor', 'auto'),
                plot_def.get('marker_edgecolor', 'auto'),
                plot_def.get('marker_every', None),
                plot_def.get('fill_alpha', 0.0)
            )

            # Set color button appearance
            color = plot_def.get('color', '#1f77b4')
            plot_ui.color_btn.config(bg=color)

            # 条件付きプロットの場合、ファイル/列UIを非表示にする
            if plot_def.get('is_conditional', False):
                plot_ui.set_conditional_mode(
                    True, plot_def.get('group_values', {}))

    def refresh_property_list(self):
        # clear previous dynamic rows but keep header and buttons
        for w in list(self.prop_frame.winfo_children()):
            if w in (self.hdr, self.btn_fr):
                continue
            w.destroy()

        # update element list (hide internal/plot keys)
        _hide = {'plot', 'plots', 'xticks_data', 'yticks_data'}
        all_keys = list(self.controller.config_manager.get_config().keys())
        elems = [k for k in all_keys if k not in _hide and not (
            isinstance(k, str) and k.endswith('_data'))]
        self.elem_menu['values'] = elems
        if self.element_var.get() not in elems and elems:
            self.element_var.set(elems[0])

        # populate defaults menu checkbuttons
        try:
            self.defaults_menu.delete(0, tk.END)
            all_defaults = list(self.controller.config_manager.default_config.keys()) if hasattr(
                self.controller.config_manager, 'default_config') else []
            defaults = [k for k in all_defaults if k not in _hide]
            self._default_vars = {}
            for k in defaults:
                v = tk.BooleanVar(value=bool(
                    self.controller.config_manager.get_config(k).get('visible', True)))
                self._default_vars[k] = v

                def make_cmd(key, var):
                    return lambda: (self.controller.on_property_change(key, 'visible', var.get()), self.controller.refresh_all())
                self.defaults_menu.add_checkbutton(
                    label=k, variable=v, command=make_cmd(k, v))
        except Exception:
            pass

        target = self.element_var.get()
        config = self.controller.config_manager.get_config(target) or {}

        exclude_keys = ["x_col", "y_col", "x_file", "y_file"]

        # Special UI for tick configuration (xticks/yticks)
        if target in ('xticks', 'yticks'):
            try:
                ch = self.controller.main_window.canvas_handler
                ax = ch.ax
                if target == 'xticks':
                    cur_min, cur_max = ax.get_xlim()
                    cur_ticks = ax.get_xticks()
                else:
                    cur_min, cur_max = ax.get_ylim()
                    cur_ticks = ax.get_yticks()
                cur_step = None
                if len(cur_ticks) >= 2:
                    try:
                        cur_step = float(cur_ticks[1] - cur_ticks[0])
                    except Exception:
                        cur_step = None
            except Exception:
                cur_min = cur_max = cur_step = None

            # get effective config (respect per-data overrides)
            eff = dict(self.controller.config_manager.get_config(target) or {})
            # per_data がある場合、ファイル固有の設定をマージして表示
            if eff.get('per_data'):
                data_map_key = f"{target}_data"
                data_map = self.controller.config_manager.current_config.get(data_map_key, {})
                plots_list = self.controller.config_manager.get_plots()
                if plots_list:
                    pk = plots_list[0]
                else:
                    pk = self.controller.config_manager.get_config('plot') or {}
                if target == 'xticks':
                    fk = pk.get('x_file', '')
                else:
                    fk = pk.get('y_file', '')
                if fk and fk in data_map:
                    eff.update(data_map[fk])

            def _make_row(label_text, key_name, default_val, is_float=False):
                r = tk.Frame(self.prop_frame, bg="#ffffff")
                r.pack(fill=tk.X, pady=2)
                tk.Label(r, text=label_text, width=12,
                         anchor='w', bg="#ffffff").pack(side=tk.LEFT)
                val = eff.get(key_name)
                if val is None:
                    v = default_val
                else:
                    v = val
                ent = tk.Entry(r)
                if v is not None:
                    try:
                        ent.insert(0, str(v))
                    except Exception:
                        ent.insert(0, '')
                ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)

                def commit(e=None):
                    s = ent.get()
                    if s == '':
                        # treat empty as None
                        self.controller.on_property_change(
                            target, key_name, None)
                        return
                    try:
                        if is_float:
                            valc = float(s)
                        else:
                            # allow int or float
                            if '.' in s or 'e' in s.lower():
                                valc = float(s)
                            else:
                                valc = int(s)
                        self.controller.on_property_change(
                            target, key_name, valc)
                    except Exception:
                        # fallback to string
                        self.controller.on_property_change(target, key_name, s)

                ent.bind('<Return>', lambda e: commit())
                ent.bind('<FocusOut>', lambda e: commit())

            # min, max, step, minor, visible, per_data
            _make_row('min', 'min', cur_min, is_float=True)
            _make_row('max', 'max', cur_max, is_float=True)
            _make_row('step', 'step', cur_step, is_float=True)
            # minor (integer)
            r = tk.Frame(self.prop_frame, bg="#ffffff")
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text='minor', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            minor_val = eff.get('minor')
            minor_ent = tk.Entry(r)
            if minor_val is not None:
                minor_ent.insert(0, str(minor_val))
            minor_ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            minor_ent.bind('<Return>', lambda e: self.controller.on_property_change(
                target, 'minor', int(minor_ent.get()) if minor_ent.get() else None))
            minor_ent.bind('<FocusOut>', lambda e: self.controller.on_property_change(
                target, 'minor', int(minor_ent.get()) if minor_ent.get() else None))

            # --- ここから新しい軸詳細設定 ---

            # direction (目盛り向き: in/out/inout)
            r_dir = tk.Frame(self.prop_frame, bg="#ffffff")
            r_dir.pack(fill=tk.X, pady=2)
            tk.Label(r_dir, text='direction', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            dir_cb = ttk.Combobox(r_dir, state='readonly',
                                  values=['in', 'out', 'inout'], width=8)
            dir_cb.set(eff.get('direction', 'in'))
            dir_cb.pack(side=tk.RIGHT)
            dir_cb.bind('<<ComboboxSelected>>', lambda e, t=target: self.controller.on_property_change(
                t, 'direction', dir_cb.get()))

            # labelsize (目盛りラベルサイズ)
            _make_row('labelsize', 'labelsize', eff.get('labelsize', 10), is_float=True)

            # scale (軸スケール: linear/log/symlog)
            r_sc = tk.Frame(self.prop_frame, bg="#ffffff")
            r_sc.pack(fill=tk.X, pady=2)
            tk.Label(r_sc, text='scale', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            sc_cb = ttk.Combobox(r_sc, state='readonly',
                                 values=['linear', 'log', 'symlog'], width=8)
            sc_cb.set(eff.get('scale', 'linear'))
            sc_cb.pack(side=tk.RIGHT)
            sc_cb.bind('<<ComboboxSelected>>', lambda e, t=target: self.controller.on_property_change(
                t, 'scale', sc_cb.get()))

            # format (ラベル書式: plain/sci)
            r_fmt = tk.Frame(self.prop_frame, bg="#ffffff")
            r_fmt.pack(fill=tk.X, pady=2)
            tk.Label(r_fmt, text='format', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            fmt_cb = ttk.Combobox(r_fmt, state='readonly',
                                  values=['plain', 'sci'], width=8)
            fmt_cb.set(eff.get('format', 'plain'))
            fmt_cb.pack(side=tk.RIGHT)
            fmt_cb.bind('<<ComboboxSelected>>', lambda e, t=target: self.controller.on_property_change(
                t, 'format', fmt_cb.get()))

            # visible
            r2 = tk.Frame(self.prop_frame, bg="#ffffff")
            r2.pack(fill=tk.X, pady=2)
            tk.Label(r2, text='visible', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            vis_cb = ttk.Combobox(r2, state='readonly', values=[
                                  'True', 'False'], width=8)
            vis_cb.set('False' if str(eff.get('visible', True)).lower().strip() == 'false' else 'True')
            vis_cb.pack(side=tk.RIGHT)
            vis_cb.bind('<<ComboboxSelected>>', lambda e, t=target: self.controller.on_property_change(
                t, 'visible', vis_cb.get().lower() == 'true'))

            # per_data
            r3 = tk.Frame(self.prop_frame, bg="#ffffff")
            r3.pack(fill=tk.X, pady=2)
            tk.Label(r3, text='per_data', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            pd_cb = ttk.Combobox(r3, state='readonly', values=[
                                 'True', 'False'], width=8)
            pd_cb.set('False' if str(eff.get('per_data', True)).lower().strip() == 'false' else 'True')
            pd_cb.pack(side=tk.RIGHT)
            pd_cb.bind('<<ComboboxSelected>>', lambda e, t=target: self.controller.on_property_change(
                t, 'per_data', pd_cb.get().lower() == 'true'))

            return
        # end special xticks/yticks UI

        # helper: add color picker button
        def make_color_button(parent_row, tgt, key, color_val):
            btn = tk.Button(parent_row, bg=color_val or '#000000', width=10)

            def pick():
                col = colorchooser.askcolor(initialcolor=color_val)[1]
                if col:
                    self.controller.on_property_change(tgt, key, col)
                    btn.config(bg=col)
                    try:
                        self.controller.refresh_all()
                    except Exception:
                        pass
            btn.config(command=pick)
            btn.pack(side=tk.RIGHT)

        # legend special UI (simple)
        if target == 'legend':
            fr = tk.Frame(self.prop_frame, bg="#ffffff")
            fr.pack(fill=tk.X, pady=2)
            tk.Label(fr, text='show', width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)
            show_cb = ttk.Combobox(fr, state='readonly', values=[
                                   'True', 'False'], width=8)
            show_cb.set('True' if str(config.get('show', False)).lower().strip() == 'true' else 'False')
            show_cb.pack(side=tk.RIGHT)
            show_cb.bind('<<ComboboxSelected>>', lambda e: self.controller.on_property_change(
                'legend', 'show', show_cb.get().lower() == 'true'))
            return

        # generic properties
        if not isinstance(config, dict):
            return

        for key, val in config.items():
            if key in exclude_keys:
                continue
            row = tk.Frame(self.prop_frame, bg="#ffffff")
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=key, width=12, anchor='w',
                     bg="#ffffff").pack(side=tk.LEFT)

            # color fields
            if 'color' in key or key == 'color':
                make_color_button(row, target, key, val)
                continue

            # boolean (bool型、または文字列 "true"/"false" にも対応)
            is_bool = isinstance(val, bool)
            if not is_bool and isinstance(val, str) and val.strip().lower() in ('true', 'false'):
                is_bool = True
                val = val.strip().lower() == 'true'
            if is_bool:
                combo = ttk.Combobox(row, state='readonly', values=[
                                     'True', 'False'], width=8)
                combo.set('True' if val else 'False')
                combo.pack(side=tk.RIGHT)
                combo.bind('<<ComboboxSelected>>', lambda e, t=target, k=key,
                           c=combo: self.controller.on_property_change(t, k, c.get().lower() == 'true'))
                continue

            # numeric - update on Enter / FocusOut (Tab)
            if isinstance(val, (int, float)):
                var = tk.StringVar(value=str(val))
                ent = tk.Entry(row, textvariable=var)
                ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)

                def commit_numeric(v_var, tgt, k):
                    s = v_var.get()
                    if s == '':
                        return
                    try:
                        conv = int(
                            float(s)) if '.' not in s and 'e' not in s.lower() else float(s)
                        self.controller.on_property_change(tgt, k, conv)
                        try:
                            self.controller.refresh_all()
                        except Exception:
                            pass
                    except Exception:
                        pass

                ent.bind('<Return>', lambda e, v=var, t=target,
                         k=key: commit_numeric(v, t, k))
                ent.bind('<FocusOut>', lambda e, v=var, t=target,
                         k=key: commit_numeric(v, t, k))
                continue

            # default: string entry
            # font field -> combobox with representative fonts
            if key == 'font':
                fonts = ["Times New Roman", "Arial",
                         "Courier New", "Helvetica"]
                cur = str(val) if val is not None else fonts[0]
                cb = ttk.Combobox(row, values=fonts,
                                  state='readonly', width=20)
                try:
                    cb.set(cur)
                except Exception:
                    cb.set(fonts[0])
                cb.pack(side=tk.RIGHT)
                cb.bind('<<ComboboxSelected>>', lambda e, t=target, k=key, c=cb: (
                    self.controller.on_property_change(t, k, c.get()), self.controller.refresh_all()))
            else:
                ent = tk.Entry(row)
                ent.insert(0, str(val))
                ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)
                ent.bind('<Return>', lambda e, w=ent, t=target, k=key: (
                    self.controller.on_property_change(t, k, w.get()), self.controller.refresh_all()))
                ent.bind('<FocusOut>', lambda e, w=ent, t=target, k=key: (
                    self.controller.on_property_change(t, k, w.get()), self.controller.refresh_all()))

    def _add_element_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Add Element")
        dlg.transient(self)
        dlg.grab_set()
        tk.Label(dlg, text="Type:").grid(
            row=0, column=0, sticky=tk.W, padx=8, pady=6)
        type_var = tk.StringVar(value="text")
        type_combo = ttk.Combobox(
            dlg, textvariable=type_var, state='readonly',
            values=("text", "latex_text", "arrow", "hline", "vline"), width=12)
        type_combo.grid(row=0, column=1, padx=8, pady=6)

        # 動的パラメータフレーム
        param_frame = tk.Frame(dlg)
        param_frame.grid(row=1, column=0, columnspan=2, sticky='ew', padx=8)
        param_widgets = {}

        def on_type_change(e=None):
            for w in param_frame.winfo_children():
                w.destroy()
            param_widgets.clear()
            t = type_var.get()
            if t in ('text', 'latex_text'):
                tk.Label(param_frame, text="Text:").grid(row=0, column=0, sticky=tk.W, pady=2)
                txt_ent = tk.Entry(param_frame, width=30)
                txt_ent.insert(0, r"\alpha = \beta" if t == 'latex_text' else "New Text")
                txt_ent.grid(row=0, column=1, pady=2)
                param_widgets['text'] = txt_ent
            elif t == 'arrow':
                for i, (lbl, default) in enumerate([("From X:", "0"), ("From Y:", "0"),
                                                     ("To X:", "1"), ("To Y:", "1"),
                                                     ("Text:", "")]):
                    tk.Label(param_frame, text=lbl).grid(row=i, column=0, sticky=tk.W, pady=1)
                    ent = tk.Entry(param_frame, width=15)
                    ent.insert(0, default)
                    ent.grid(row=i, column=1, pady=1)
                    param_widgets[lbl.replace(":", "").replace(" ", "_").lower()] = ent
            elif t in ('hline', 'vline'):
                tk.Label(param_frame, text="Position:").grid(row=0, column=0, sticky=tk.W, pady=2)
                pos_ent = tk.Entry(param_frame, width=15)
                pos_ent.insert(0, "0")
                pos_ent.grid(row=0, column=1, pady=2)
                param_widgets['position'] = pos_ent

                tk.Label(param_frame, text="Style:").grid(row=1, column=0, sticky=tk.W, pady=2)
                ls_cb = ttk.Combobox(param_frame, state='readonly',
                                     values=['-', '--', '-.', ':'], width=8)
                ls_cb.set('--')
                ls_cb.grid(row=1, column=1, pady=2)
                param_widgets['linestyle'] = ls_cb

        type_combo.bind('<<ComboboxSelected>>', on_type_change)
        on_type_change()

        def do_add():
            t = type_var.get()
            if t == 'text':
                i = 1
                cfg = self.controller.config_manager.get_config()
                while f"text_{i}" in cfg:
                    i += 1
                key = f"text_{i}"
                txt = param_widgets.get('text')
                text_val = txt.get() if txt else "New Text"
                elem_cfg = {"text": text_val, "x": 50, "y": 50,
                            "size": 12, "color": "#000000", "font": "Arial",
                            "latex": False}
                self.controller.config_manager.add_element(key, elem_cfg)
                self.element_var.set(key)
                self.refresh_property_list()
            elif t == 'latex_text':
                i = 1
                cfg = self.controller.config_manager.get_config()
                while f"text_{i}" in cfg:
                    i += 1
                key = f"text_{i}"
                txt = param_widgets.get('text')
                text_val = txt.get() if txt else r"\alpha"
                elem_cfg = {"text": text_val, "x": 50, "y": 50,
                            "size": 14, "color": "#000000", "font": "Arial",
                            "latex": True}
                self.controller.config_manager.add_element(key, elem_cfg)
                self.element_var.set(key)
                self.refresh_property_list()
            elif t == 'arrow':
                anno = {
                    "type": "arrow",
                    "x1": param_widgets.get('from_x', tk.Entry()).get() or "0",
                    "y1": param_widgets.get('from_y', tk.Entry()).get() or "0",
                    "x2": param_widgets.get('to_x', tk.Entry()).get() or "1",
                    "y2": param_widgets.get('to_y', tk.Entry()).get() or "1",
                    "text": param_widgets.get('text', tk.Entry()).get() or "",
                    "color": "#000000", "width": 1.5, "fontsize": 10
                }
                self.controller.config_manager.add_annotation(anno)
            elif t in ('hline', 'vline'):
                pos = param_widgets.get('position', tk.Entry()).get() or "0"
                ls_w = param_widgets.get('linestyle')
                ls_val = ls_w.get() if ls_w else '--'
                anno = {
                    "type": t,
                    "position": pos,
                    "color": "#000000",
                    "width": 1.5,
                    "linestyle": ls_val,
                    "alpha": 0.8
                }
                self.controller.config_manager.add_annotation(anno)
            try:
                self.controller.refresh_all()
            except Exception:
                pass
            dlg.destroy()

        tk.Button(dlg, text="Cancel", command=dlg.destroy).grid(
            row=10, column=0, padx=8, pady=8)
        tk.Button(dlg, text="Add", command=do_add).grid(
            row=10, column=1, padx=8, pady=8)

    def _remove_selected_element(self):
        key = self.element_var.get()
        try:
            # ask confirmation before removal
            if not messagebox.askyesno("Confirm Remove", f"Remove element '{key}'?\nThis cannot be undone."):
                return
            # perform removal (ConfigManager allows deleting default elements too)
            self.controller.config_manager.remove_element(key)
            elems = list(self.controller.config_manager.get_config().keys())
            self.elem_menu['values'] = elems
            if elems:
                self.element_var.set('title' if 'title' in elems else elems[0])
            self.refresh_property_list()
            try:
                self.controller.refresh_all()
            except Exception:
                pass
        except Exception:
            pass

    # --- Tree hover preview ---
    def _on_tree_motion(self, event):
        try:
            iid = self.tree.identify_row(event.y)
            if not iid:
                self._hide_preview()
                return
            parent = self.tree.parent(iid)
            # only preview files (parent == "")
            if parent != "":
                self._hide_preview()
                return
            name = self.tree.item(iid, 'text')
            if name == self._preview_item:
                return
            self._preview_item = name
            ds = self.controller.data_manager.get_dataset(name)
            if ds is None:
                self._hide_preview()
                return
            # create/update Toplevel with small matplotlib canvas
            if self._preview_win is None or not tk.Toplevel.winfo_exists(self._preview_win):
                self._preview_win = tk.Toplevel(self)
                self._preview_win.wm_overrideredirect(True)
            else:
                for child in self._preview_win.winfo_children():
                    child.destroy()

            fig = plt.Figure(figsize=(3, 2), dpi=80)
            ax = fig.add_subplot(111)
            cols = list(ds.columns)
            max_n = 50

            def _sample(vals, n=max_n):
                L = len(vals)
                if L <= n:
                    return list(vals[:n])
                # evenly spaced indices including first and last
                step = (L - 1) / (n - 1)
                idx = [int(round(i * step)) for i in range(n)]
                # ensure indices are within bounds
                idx = [min(max(0, i), L-1) for i in idx]
                return [vals[i] for i in idx]

            try:
                if len(cols) >= 2:
                    x = ds[cols[0]].values
                    y = ds[cols[1]].values
                    sx = _sample(x)
                    sy = _sample(y)
                    ax.plot(sx, sy, linewidth=1)
                elif len(cols) == 1:
                    y = ds[cols[0]].values
                    sy = _sample(y)
                    ax.plot(sy, linewidth=1)
                else:
                    pass
            except Exception:
                try:
                    if len(cols) >= 1:
                        y = ds[cols[0]].values
                        sy = _sample(y)
                        ax.plot(sy, linewidth=1)
                except Exception:
                    pass
            ax.set_xticks([])
            ax.set_yticks([])
            canvas = FigureCanvasTkAgg(fig, master=self._preview_win)
            canvas.get_tk_widget().pack()
            x = self.winfo_rootx() + event.x + 20
            y = self.winfo_rooty() + event.y + 20
            self._preview_win.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _hide_preview(self):
        try:
            if self._preview_win is not None:
                try:
                    self._preview_win.destroy()
                except Exception:
                    pass
            self._preview_win = None
            self._preview_item = None
        except Exception:
            pass

    def update_column_combos(self, axis, columns):
        """Update column options for all plot UIs"""
        for plot_ui in self.plot_uis.values():
            if axis == 'x':
                plot_ui.set_x_columns(columns)
            else:
                plot_ui.set_y_columns(columns)
