import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.transforms import Bbox
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import numpy as np
import tkinter as tk


class CanvasHandler:
    def __init__(self, parent_frame):
        """
        matplotlibのFigureをTkinterのフレームに埋め込みます。
        """
        # FigureとAxesの生成（pyplot を使わず直接生成して状態干渉を防ぐ）
        self.fig = Figure(figsize=(6, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)

        # Tkinter用のキャンバスウィジェットを作成
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        self.controller = None
        self._dragging = False
        self._drag_target = None
        self._last_xy = (0, 0)
        self._drag_start_xy = (0, 0)  # ドラッグ開始時のピクセル位置
        self._drag_start_config = {}   # ドラッグ開始時の要素の位置設定
        self.text_artists = {}
        self.legend_artist = None
        self._hover_patches = []
        self._selection_patch = None
        self._debug_axis_patches = []
        self.static_text_artists = {}
        # axis hit detection radius in pixels
        self.axis_hit_radius = 5
        # Interactive features
        self._crosshair_enabled = False
        self._crosshair_lines = [None, None]  # [hline, vline]
        self._tooltip_enabled = True
        self._tooltip_annotation = None
        self._zoom_history = []  # list of (xlim, ylim) tuples
        self._zoom_index = -1
        self._updating = False  # 再帰的な更新を防止するフラグ

    def _sync_figure_size(self):
        """Figure のサイズを Tkinter ウィジェットに合わせる
        （ウィジェットと Figure のサイズ不一致による描画残留を防止）"""
        try:
            w = self.canvas_widget.winfo_width()
            h = self.canvas_widget.winfo_height()
            if w > 1 and h > 1:  # ウィジェットが正しくレイアウトされている場合のみ
                dpi = self.fig.get_dpi()
                self.fig.set_size_inches(w / dpi, h / dpi, forward=False)
        except Exception:
            pass

    def _clear_figure(self):
        """Figure上の全アーティストを安全にクリアする（Axesオブジェクトは保持）"""
        # Figure サイズをウィジェットに同期
        self._sync_figure_size()

        # Axesの中身をクリア
        self.ax.clear()

        # Figure レベルのテキストを安全に除去
        for txt in list(self.fig.texts):
            try:
                txt.remove()
            except Exception:
                pass

        # Figure レベルのパッチを安全に除去
        for p in list(self.fig.patches):
            try:
                p.remove()
            except Exception:
                pass

        # 余分な Axes があれば削除（メインの self.ax だけ残す）
        for ax in list(self.fig.axes):
            if ax is not self.ax:
                try:
                    self.fig.delaxes(ax)
                except Exception:
                    pass

        # インタラクティブ要素の参照をリセット
        self._crosshair_lines = [None, None]
        self._tooltip_annotation = None
        self.text_artists = {}
        self.static_text_artists = {}
        self.legend_artist = None
        self._hover_patches = []

    def update_plot(self, data_manager, config):
        """DataManager と ConfigManager の設定を使い描画する。
        複数プロット対応：plots配列がある場合は各プロット、なければ従来のplot設定を使用。
        """
        # 再帰的な呼び出しを防止
        if self._updating:
            return
        self._updating = True
        try:
            self._update_plot_impl(data_manager, config)
        finally:
            self._updating = False

    def _update_plot_impl(self, data_manager, config):
        """update_plot の実装本体"""
        self._clear_figure()

        # Check for conditional plots (from ConditionalPlotPanel)
        conditional_plots = config.get("conditional_plots", [])
        if conditional_plots:
            self._plot_conditional_series(config, conditional_plots)
            try:
                canvas_conf = config.get("canvas", {})
                self.axis_hit_radius = int(canvas_conf.get(
                    'axis_hit_radius', self.axis_hit_radius))
            except Exception:
                pass
            return

        # Check if multiple plots are defined
        plots = config.get("plots", [])
        if plots:
            # Prepare colormap for multiple plots automatic coloring
            num_plots = len(plots)
            if num_plots > 1:
                colormap_name = config.get("plot", {}).get("colormap", "tab10")
                try:
                    cmap = plt.get_cmap(colormap_name)
                except Exception:
                    cmap = plt.get_cmap("tab10")
            else:
                cmap = None

            # Draw multiple plots
            for plot_idx, plot_def in enumerate(plots):
                # Auto-assign color for multiple plots
                if num_plots > 1 and cmap:
                    auto_color = cmap(plot_idx / max(num_plots - 1, 1))
                else:
                    auto_color = None

                self._plot_from_definition(
                    data_manager, config, plot_def, plot_idx, auto_color)
            # Apply common style settings after drawing multiple plots
            try:
                self._apply_style_settings(config)
            except Exception:
                pass
        else:
            # Fallback to single plot (backward compatibility)
            plot_conf = config.get("plot", {})
            if "group_by" in plot_conf and plot_conf.get("group_by"):
                self._plot_multi_series(data_manager, config)
            else:
                self._plot_single_series(data_manager, config)

        try:
            canvas_conf = config.get("canvas", {})
            self.axis_hit_radius = int(canvas_conf.get(
                'axis_hit_radius', self.axis_hit_radius))
        except Exception:
            pass

    def _plot_from_definition(self, data_manager, config, plot_def, plot_index, auto_color=None):
        """Draw a plot from a plot definition dict

        Args:
            data_manager: DataManager instance
            config: Full config dict
            plot_def: Plot definition dict
            plot_index: Index of this plot in plots array
            auto_color: Auto-assigned color for multiple plots (matplotlib color)
        """
        # --- 条件付きプロット（インラインデータ）の場合 ---
        if plot_def.get('is_conditional', False):
            self._plot_conditional_definition(plot_def, auto_color)
            return

        x_file = plot_def.get("x_file")
        y_file = plot_def.get("y_file")
        x_col = plot_def.get("x_col")
        y_col = plot_def.get("y_col")

        # y_colをリストに正規化（複数y列対応）
        if isinstance(y_col, str):
            y_cols = [y_col] if y_col else []
        elif isinstance(y_col, list):
            y_cols = y_col
        else:
            y_cols = []

        if not y_cols or not x_col or not x_file or not y_file:
            return

        df_x = data_manager.get_dataset(x_file) if x_file else None
        df_y = data_manager.get_dataset(y_file) if y_file else None

        # カラーマップの準備（複数y列用）
        # 複数プロット時は auto_color を使用、単一プロット内の複数y列は colormap を使用
        if len(y_cols) > 1 and auto_color is None:
            colormap_name = plot_def.get("colormap", "tab10")
            try:
                cmap = plt.get_cmap(colormap_name)
            except Exception:
                cmap = plt.get_cmap("tab10")
        else:
            cmap = None

        start = int(plot_def.get("start_row", 0))
        end = int(plot_def.get("end_row", -1))

        # linestyle / marker
        ls = plot_def.get("linestyle", "-")
        if ls == 'None':
            ls = 'none'
        mk = plot_def.get("marker", "None")
        if mk == 'None':
            mk = None

        # マーカー詳細設定
        mk_size = plot_def.get("marker_size", 6)
        mk_facecolor = plot_def.get("marker_facecolor", "auto")
        mk_edgecolor = plot_def.get("marker_edgecolor", "auto")
        mk_every = plot_def.get("marker_every", None)
        fill_alpha = plot_def.get("fill_alpha", 0.0)

        try:
            mk_size = float(mk_size) if mk_size else 6
        except (ValueError, TypeError):
            mk_size = 6
        try:
            fill_alpha = float(fill_alpha) if fill_alpha else 0.0
        except (ValueError, TypeError):
            fill_alpha = 0.0
        try:
            mk_every = int(mk_every) if mk_every else None
        except (ValueError, TypeError):
            mk_every = None

        # 各y列についてプロット
        for y_idx, y_col_name in enumerate(y_cols):
            if not y_col_name:
                continue

            # 色の決定：ユーザー設定色 > auto_color > colormap > デフォルト
            user_color = plot_def.get("color")
            if user_color and user_color != "#1f77b4":
                color = user_color
            elif auto_color is not None:
                color = auto_color
            elif len(y_cols) > 1 and cmap:
                color = cmap(y_idx / max(len(y_cols) - 1, 1))
            else:
                color = plot_def.get("color", "#1f77b4")

            # ラベルの決定
            custom_label = plot_def.get("label", "")
            if custom_label:
                if len(y_cols) > 1:
                    label = f"{custom_label} - {y_col_name}"
                else:
                    label = custom_label
            else:
                label = y_col_name

            # マーカーの色の決定
            mfc = color if mk_facecolor == "auto" else mk_facecolor
            mec = color if mk_edgecolor == "auto" else mk_edgecolor

            plot_kwargs = dict(
                color=color,
                linewidth=plot_def.get("width", 2.0),
                linestyle=ls,
                marker=mk,
                markersize=mk_size,
                markerfacecolor=mfc,
                markeredgecolor=mec,
                markevery=mk_every,
                label=label
            )

            if df_x is not None and df_y is not None and x_col in df_x.columns and y_col_name in df_y.columns:
                try:
                    x_data = df_x[x_col].values
                    y_data = df_y[y_col_name].values
                    length = min(len(x_data), len(y_data))
                    if end != -1:
                        length = min(length, end - start)

                    xp = x_data[start:start+length]
                    yp = y_data[start:start+length]
                    self.ax.plot(xp, yp, **plot_kwargs)
                    if fill_alpha > 0:
                        self.ax.fill_between(xp, yp, alpha=fill_alpha, color=color)
                except Exception as e:
                    print(f"Plot Error ({y_col_name}): {e}")
            else:
                df = None
                if df_x is not None and x_file == y_file:
                    df = df_x
                elif df_x is None and df_y is not None and x_file == y_file:
                    df = df_y

                if df is not None and x_col in df.columns and y_col_name in df.columns:
                    try:
                        if end == -1:
                            sub_df = df.iloc[start:]
                        else:
                            sub_df = df.iloc[start:end]

                        xp = sub_df[x_col].values
                        yp = sub_df[y_col_name].values
                        self.ax.plot(xp, yp, **plot_kwargs)
                        if fill_alpha > 0:
                            self.ax.fill_between(xp, yp, alpha=fill_alpha, color=color)
                    except Exception as e:
                        print(f"Plot Error ({y_col_name}): {e}")

    def _plot_single_series(self, data_manager, config):
        """単一シリーズのプロット処理（複数y列対応）"""
        plot_conf = config.get("plot", {})
        x_file = plot_conf.get("x_file")
        y_file = plot_conf.get("y_file")
        x_col = plot_conf.get("x_col")
        y_col = plot_conf.get("y_col")

        # y_colをリストに正規化（複数y列対応）
        if isinstance(y_col, str):
            y_cols = [y_col] if y_col else []
        elif isinstance(y_col, list):
            y_cols = y_col
        else:
            y_cols = []

        if not y_cols or not x_col:
            self._apply_style_settings(config)
            return

        df_x = data_manager.get_dataset(x_file) if x_file else None
        df_y = data_manager.get_dataset(y_file) if y_file else None

        # カラーマップの準備（複数y列用）
        if len(y_cols) > 1:
            colormap_name = plot_conf.get("colormap", "tab10")
            try:
                cmap = plt.get_cmap(colormap_name)
            except Exception:
                cmap = plt.get_cmap("tab10")
        else:
            cmap = None

        start = int(plot_conf.get("start_row", 0))
        end = int(plot_conf.get("end_row", -1))

        # 各y列についてプロット
        for y_idx, y_col_name in enumerate(y_cols):
            if not y_col_name:
                continue

            # 色の決定
            if len(y_cols) > 1 and cmap:
                # 複数y列の場合はカラーマップから自動選択
                color = cmap(y_idx / max(len(y_cols) - 1, 1))
            else:
                # 単一y列の場合は設定から使用
                color = plot_conf.get("color", "#1f77b4")

            # データが別ファイルの場合も長さを合わせてプロット
            if df_x is not None and df_y is not None and x_col in df_x.columns and y_col_name in df_y.columns:
                try:
                    x_data = df_x[x_col].values
                    y_data = df_y[y_col_name].values
                    length = min(len(x_data), len(y_data))
                    if end != -1:
                        length = min(length, end - start)

                    label = plot_conf.get("label") if len(
                        y_cols) == 1 else y_col_name
                    self.ax.plot(x_data[start:start+length], y_data[start:start+length],
                                 color=color,
                                 linewidth=plot_conf.get("width", 2.0),
                                 label=label)
                except Exception as e:
                    print(f"Plot Error ({y_col_name}): {e}")
            else:
                # 単一ファイルで x_col,y_col が同じ DataFrame にある場合にも対応
                df = None
                if df_x is not None and x_file == y_file:
                    df = df_x
                elif df_x is None and df_y is not None and x_file == y_file:
                    df = df_y

                if df is not None and x_col in df.columns and y_col_name in df.columns:
                    try:
                        if end == -1:
                            sub_df = df.iloc[start:]
                        else:
                            sub_df = df.iloc[start:end]

                        label = plot_conf.get("label") if len(
                            y_cols) == 1 else y_col_name
                        self.ax.plot(sub_df[x_col], sub_df[y_col_name],
                                     color=color,
                                     linewidth=plot_conf.get("width", 2.0),
                                     label=label)
                    except Exception as e:
                        print(f"Plot Error ({y_col_name}): {e}")

        # スタイル設定を適用
        self._apply_style_settings(config)

    def _plot_multi_series(self, data_manager, config):
        """複数シリーズのプロット処理（group_by対応）"""
        plot_conf = config.get("plot", {})
        x_file = plot_conf.get("x_file")
        y_file = plot_conf.get("y_file")
        x_col = plot_conf.get("x_col")
        y_col = plot_conf.get("y_col")

        # グループ化の設定
        group_by = plot_conf.get("group_by", [])
        if isinstance(group_by, str):
            group_by = [group_by]

        color_by = plot_conf.get("color_by")
        marker_by = plot_conf.get("marker_by")
        # {"single": "none", "multi": "auto"}
        mark_face = plot_conf.get("mark_face", {})

        df = data_manager.get_dataset(x_file if x_file == y_file else x_file)
        if df is None or x_col not in df.columns or y_col not in df.columns:
            # フォールバック
            self._plot_single_series(data_manager, config)
            return

        try:
            # カラーマップの取得
            colormap_name = plot_conf.get("colormap", "viridis")
            try:
                cmap = plt.get_cmap(colormap_name)
            except Exception:
                cmap = plt.get_cmap("viridis")

            # マーカーリストの取得
            markers = plot_conf.get("markers", ["o", "s", "^", "D"])

            # グループ化キーで一意な値を取得
            if color_by and color_by in df.columns:
                unique_colors = sorted(df[color_by].unique())
                colors = [cmap(i / max(len(unique_colors) - 1, 1))
                          for i in range(len(unique_colors))]
            else:
                unique_colors = [None]
                colors = [cmap(0)]

            if marker_by and marker_by in df.columns:
                unique_markers = sorted(df[marker_by].unique())
            else:
                unique_markers = [None]

            # プロット処理
            for color_idx, color_val in enumerate(unique_colors):
                color = colors[color_idx]

                for marker_idx, marker_val in enumerate(unique_markers):
                    marker = markers[marker_idx % len(markers)]

                    # フィルタリング
                    subset = df.copy()
                    if color_by and color_val is not None:
                        subset = subset[subset[color_by] == color_val]
                    if marker_by and marker_val is not None:
                        subset = subset[subset[marker_by] == marker_val]

                    if subset.empty:
                        continue

                    # ソート（通常はx_colでソート）
                    subset = subset.sort_values(x_col)

                    # ラベル生成
                    label_parts = []
                    if color_by and color_val is not None:
                        label_parts.append(f"{color_by}={color_val}")
                    if marker_by and marker_val is not None:
                        label_parts.append(f"{marker_by}={marker_val}")
                    label = " ".join(
                        label_parts) if label_parts else f"Series {color_idx}-{marker_idx}"

                    # マーカーフェイスの決定
                    markerfacecolor = color
                    if marker_by and marker_val in mark_face:
                        if mark_face[marker_val] == "none":
                            markerfacecolor = "none"

                    # プロット
                    self.ax.plot(
                        subset[x_col],
                        subset[y_col],
                        marker=marker,
                        markersize=plot_conf.get("markersize", 8),
                        linestyle='-',
                        color=color,
                        linewidth=plot_conf.get("linewidth", 2.0),
                        markerfacecolor=markerfacecolor,
                        markeredgewidth=plot_conf.get("markeredgewidth", 1),
                        label=label
                    )
        except Exception as e:
            print(f"Multi-series plot error: {e}")
            # フォールバック
            self._plot_single_series(data_manager, config)
            return

        # スタイル設定を適用
        self._apply_style_settings(config)

    def _plot_conditional_definition(self, plot_def, auto_color=None):
        """条件付きプロット定義（インラインデータ）を1系列描画する。

        Args:
            plot_def: インラインx_data/y_dataを持つプロット定義
            auto_color: 自動割り当て色（使用しない場合はplot_defの色を使用）
        """
        x_data = plot_def.get("x_data", [])
        y_data = plot_def.get("y_data", [])
        if not x_data or not y_data:
            return

        label = plot_def.get("label", "")
        color = plot_def.get("color", "#1f77b4")
        width = plot_def.get("width", 1.5)
        ls = plot_def.get("linestyle", "-")
        if ls == 'None':
            ls = 'none'
        mk = plot_def.get("marker", "o")
        if mk == 'None':
            mk = None
        mk_size = plot_def.get("marker_size", 8)
        mk_facecolor = plot_def.get("marker_facecolor", "auto")
        mk_edgecolor = plot_def.get("marker_edgecolor", "auto")
        mk_every = plot_def.get("marker_every", None)
        fill_alpha = plot_def.get("fill_alpha", 0.0)

        try:
            mk_size = float(mk_size)
        except (ValueError, TypeError):
            mk_size = 8
        try:
            fill_alpha = float(fill_alpha)
        except (ValueError, TypeError):
            fill_alpha = 0.0
        try:
            mk_every = int(mk_every) if mk_every else None
        except (ValueError, TypeError):
            mk_every = None

        mfc = color if mk_facecolor == "auto" else mk_facecolor
        mec = color if mk_edgecolor == "auto" else mk_edgecolor

        plot_kwargs = dict(
            color=color,
            linewidth=width,
            linestyle=ls,
            marker=mk,
            markersize=mk_size,
            markerfacecolor=mfc,
            markeredgecolor=mec,
            markevery=mk_every,
            label=label
        )

        try:
            self.ax.plot(x_data, y_data, **plot_kwargs)
            if fill_alpha > 0:
                self.ax.fill_between(x_data, y_data, alpha=fill_alpha, color=color)
        except Exception as e:
            print(f"Conditional definition plot error: {e}")

    def _plot_conditional_series(self, config, conditional_plots):
        """ConditionalDataManager から生成されたプロット定義を描画する。

        各プロット定義は x_data, y_data を直接保持しているため
        DataManager を介さず直接描画する。

        Args:
            config: Full config dict
            conditional_plots: list of plot definition dicts from
                               ConditionalDataManager.generate_plot_definitions()
        """
        try:
            for plot_def in conditional_plots:
                x_data = plot_def.get("x_data", [])
                y_data = plot_def.get("y_data", [])
                label = plot_def.get("label", "")
                color = plot_def.get("color", "#1f77b4")
                width = plot_def.get("width", 1.5)
                ls = plot_def.get("linestyle", "-")
                if ls == 'None':
                    ls = 'none'
                mk = plot_def.get("marker", "o")
                if mk == 'None':
                    mk = None
                mk_size = plot_def.get("marker_size", 8)
                mfc = plot_def.get("marker_facecolor", color)
                mec = plot_def.get("marker_edgecolor", color)
                mk_every = plot_def.get("marker_every", None)
                fill_alpha = plot_def.get("fill_alpha", 0.0)

                try:
                    mk_size = float(mk_size)
                except (ValueError, TypeError):
                    mk_size = 8
                try:
                    fill_alpha = float(fill_alpha)
                except (ValueError, TypeError):
                    fill_alpha = 0.0

                if not x_data or not y_data:
                    continue

                plot_kwargs = dict(
                    color=color,
                    linewidth=width,
                    linestyle=ls,
                    marker=mk,
                    markersize=mk_size,
                    markerfacecolor=mfc,
                    markeredgecolor=mec,
                    markevery=mk_every,
                    label=label
                )

                self.ax.plot(x_data, y_data, **plot_kwargs)

                if fill_alpha > 0:
                    self.ax.fill_between(
                        x_data, y_data, alpha=fill_alpha, color=color)

        except Exception as e:
            print(f"Conditional plot error: {e}")

        # スタイル設定を適用
        self._apply_style_settings(config)

    def _apply_style_settings(self, config):
        """グラフのスタイル設定を適用"""
        try:
            # キャンバス設定
            canvas_conf = config.get("canvas", {})
            self.ax.grid(canvas_conf.get("grid", True))
            self.fig.patch.set_facecolor(
                canvas_conf.get("facecolor", "#ffffff"))

            # NOTE: Figure サイズはウィジェットに自動同期される。
            # figwidth/figheight はエクスポート時のみ使用。

            # スパイン設定
            try:
                for spine_name in ['top', 'right', 'left', 'bottom']:
                    vis = canvas_conf.get(f'spine_{spine_name}', True)
                    if isinstance(vis, str):
                        vis = vis.lower() == 'true'
                    self.ax.spines[spine_name].set_visible(vis)
                spine_width = float(canvas_conf.get('spine_width', 1.0))
                for spine in self.ax.spines.values():
                    spine.set_linewidth(spine_width)
            except Exception:
                pass

            # 軸の目盛り範囲と刻度の設定
            plot_conf = config.get("plot", {})
            try:
                xt = config.get('xticks', {}) or {}
                yt = config.get('yticks', {}) or {}

                # per_data フラグがある場合はファイル固有の設定とマージ
                plots_arr = config.get('plots', [])
                try:
                    if xt.get('per_data'):
                        xf = plot_conf.get('x_file')
                        if not xf and plots_arr:
                            xf = plots_arr[0].get('x_file')
                        if xf and isinstance(config.get('xticks_data', {}), dict) and config.get('xticks_data', {}).get(xf):
                            tmp = dict(xt)
                            tmp.update(config.get('xticks_data', {}).get(xf))
                            xt = tmp
                except Exception:
                    pass
                try:
                    if yt.get('per_data'):
                        yf = plot_conf.get('y_file')
                        if not yf and plots_arr:
                            yf = plots_arr[0].get('y_file')
                        if yf and isinstance(config.get('yticks_data', {}), dict) and config.get('yticks_data', {}).get(yf):
                            tmp = dict(yt)
                            tmp.update(config.get('yticks_data', {}).get(yf))
                            yt = tmp
                except Exception:
                    pass

                # 対数スケール設定（目盛り範囲設定の前に適用）
                try:
                    x_scale = xt.get('scale', 'linear')
                    if x_scale in ('log', 'log10'):
                        self.ax.set_xscale('log')
                    elif x_scale == 'symlog':
                        self.ax.set_xscale('symlog')
                    else:
                        self.ax.set_xscale('linear')
                except Exception:
                    pass
                try:
                    y_scale = yt.get('scale', 'linear')
                    if y_scale in ('log', 'log10'):
                        self.ax.set_yscale('log')
                    elif y_scale == 'symlog':
                        self.ax.set_yscale('symlog')
                    else:
                        self.ax.set_yscale('linear')
                except Exception:
                    pass

                # X軸の設定
                if isinstance(xt.get('visible', True), bool):
                    self.ax.xaxis.set_visible(xt.get('visible', True))

                lx = None
                rx = None
                if xt:
                    xmin = xt.get('min')
                    xmax = xt.get('max')
                    xstep = xt.get('step')
                    if xmin is not None or xmax is not None:
                        lx = None if xmin in (None, '') else float(xmin)
                        rx = None if xmax in (None, '') else float(xmax)
                        self.ax.set_xlim(left=lx, right=rx)
                    if xstep not in (None, ''):
                        try:
                            sx = float(xstep)
                            curx = self.ax.get_xlim()
                            start = curx[0] if lx is None else lx
                            end = curx[1] if rx is None else rx
                            ticks = []
                            v = start
                            if sx != 0 and start is not None and end is not None:
                                while v <= end + 1e-9:
                                    ticks.append(v)
                                    v += sx
                            self.ax.set_xticks(ticks)
                        except Exception:
                            pass

                    minor = xt.get('minor') if isinstance(xt, dict) else None
                    try:
                        if minor not in (None, ''):
                            n = int(minor)
                            if n > 0:
                                self.ax.xaxis.set_minor_locator(
                                    mticker.AutoMinorLocator(n))
                    except Exception:
                        pass

                # Y軸の設定
                if isinstance(yt.get('visible', True), bool):
                    self.ax.yaxis.set_visible(yt.get('visible', True))

                ly = None
                ry = None
                if yt:
                    ymin = yt.get('min')
                    ymax = yt.get('max')
                    ystep = yt.get('step')
                    if ymin is not None or ymax is not None:
                        ly = None if ymin in (None, '') else float(ymin)
                        ry = None if ymax in (None, '') else float(ymax)
                        self.ax.set_ylim(bottom=ly, top=ry)
                    if ystep not in (None, ''):
                        try:
                            sy = float(ystep)
                            cury = self.ax.get_ylim()
                            starty = cury[0] if ly is None else ly
                            endy = cury[1] if ry is None else ry
                            ticks = []
                            v = starty
                            if sy != 0 and starty is not None and endy is not None:
                                while v <= endy + 1e-9:
                                    ticks.append(v)
                                    v += sy
                                self.ax.set_yticks(ticks)
                        except Exception:
                            pass

                    minor_y = yt.get('minor') if isinstance(yt, dict) else None
                    try:
                        if minor_y not in (None, ''):
                            ny = int(minor_y)
                            if ny > 0:
                                self.ax.yaxis.set_minor_locator(
                                    mticker.AutoMinorLocator(ny))
                    except Exception:
                        pass

                # 目盛りの向き (direction: in/out/inout)
                try:
                    x_dir = xt.get('direction', 'in')
                    y_dir = yt.get('direction', 'in')
                    x_labelsize = xt.get('labelsize', 10)
                    y_labelsize = yt.get('labelsize', 10)
                    self.ax.tick_params(axis='x', which='both', direction=x_dir,
                                       labelsize=float(x_labelsize))
                    self.ax.tick_params(axis='y', which='both', direction=y_dir,
                                       labelsize=float(y_labelsize))
                    # minor tick style
                    self.ax.tick_params(which='minor', length=4, color='0.2')
                except Exception:
                    pass

                # 軸ラベル書式 (scientific notation)
                try:
                    x_fmt = xt.get('format', 'plain')
                    y_fmt = yt.get('format', 'plain')
                    x_sc = xt.get('scale', 'linear')
                    y_sc = yt.get('scale', 'linear')
                    if x_fmt == 'sci' and x_sc == 'linear':
                        self.ax.ticklabel_format(axis='x', style='sci', scilimits=(0, 0))
                    if y_fmt == 'sci' and y_sc == 'linear':
                        self.ax.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
                except Exception:
                    pass
            except Exception:
                pass

            # テキスト要素の描画
            # 1. 静的テキスト要素（title, xlabel, ylabel）
            for key in ["title", "xlabel", "ylabel"]:
                c = config.get(key, {})
                if not c.get('visible', True):
                    continue
                try:
                    ta = self.fig.text(
                        c.get("x", 50) / 100,
                        c.get("y", 50) / 100,
                        c.get("text", ""),
                        fontsize=c.get("size", 12),
                        color=c.get("color", "#000000"),
                        fontfamily=c.get("font", "Arial"),
                        weight=c.get("weight", "normal"),
                        ha='center',
                        va='center',
                        rotation=c.get("rotation", 0),
                    )
                    self.static_text_artists[key] = ta
                except Exception:
                    pass

            # 2. カスタムテキスト要素（text_*） - LaTeX対応
            self.text_artists = {}
            for k, v in config.items():
                if k.startswith("text_") and isinstance(v, dict):
                    try:
                        if not v.get('visible', True):
                            continue
                        txt = v.get("text", "")
                        use_latex = v.get("latex", False)
                        if use_latex and txt:
                            txt = f"${txt}$" if not txt.startswith('$') else txt
                        ta = self.fig.text(
                            v.get("x", 50) / 100,
                            v.get("y", 50) / 100,
                            txt,
                            fontsize=v.get("size", 12),
                            color=v.get("color", "#000000"),
                            fontfamily=v.get("font", "Arial"),
                            weight=v.get("weight", "normal"),
                            ha=v.get("ha", "center"),
                            va=v.get("va", "center"),
                            rotation=v.get("rotation", 0),
                        )
                        self.text_artists[k] = ta
                    except Exception:
                        pass

            # 3. 凡例の表示
            legend_conf = config.get("legend", {})
            try:
                has_labels = False
                for line in self.ax.get_lines():
                    lbl = line.get_label()
                    if lbl and not lbl.startswith('_'):
                        has_labels = True
                        break

                should_show = bool(legend_conf.get(
                    "show", False)) or has_labels

                if should_show:
                    if 'x' in legend_conf or 'y' in legend_conf:
                        bx = legend_conf.get('x', 50) / 100.0
                        by = 1.0 - (legend_conf.get('y', 50) / 100.0)
                        self.legend_artist = self.ax.legend(
                            loc=legend_conf.get("location", "best"),
                            fontsize=legend_conf.get("fontsize", 10),
                            bbox_to_anchor=(bx, by),
                            bbox_transform=self.fig.transFigure
                        )
                    else:
                        self.legend_artist = self.ax.legend(
                            loc=legend_conf.get("location", "best"),
                            fontsize=legend_conf.get("fontsize", 10)
                        )
                else:
                    self.legend_artist = None
            except Exception:
                self.legend_artist = None

            # 4. アノテーションの描画（矢印、水平線、垂直線）
            annotations = config.get("annotations", [])
            for anno in annotations:
                try:
                    atype = anno.get("type", "")
                    acolor = anno.get("color", "#000000")
                    awidth = float(anno.get("width", 1.5))
                    als = anno.get("linestyle", "-")

                    if atype == "arrow":
                        x1 = float(anno.get("x1", 0))
                        y1 = float(anno.get("y1", 0))
                        x2 = float(anno.get("x2", 1))
                        y2 = float(anno.get("y2", 1))
                        atext = anno.get("text", "")
                        self.ax.annotate(
                            atext, xy=(x2, y2), xytext=(x1, y1),
                            arrowprops=dict(arrowstyle='->', color=acolor, lw=awidth),
                            fontsize=float(anno.get("fontsize", 10)),
                            color=acolor, ha='center', va='center'
                        )
                    elif atype == "hline":
                        ypos = float(anno.get("position", 0))
                        self.ax.axhline(y=ypos, color=acolor, linewidth=awidth,
                                        linestyle=als, alpha=float(anno.get("alpha", 0.8)))
                    elif atype == "vline":
                        xpos = float(anno.get("position", 0))
                        self.ax.axvline(x=xpos, color=acolor, linewidth=awidth,
                                        linestyle=als, alpha=float(anno.get("alpha", 0.8)))
                except Exception:
                    pass

            # キャンバスを描画（サイズ同期後に描画）
            self._sync_figure_size()
            self.canvas.draw()
        except Exception as e:
            print(f"Style application error: {e}")
            self._sync_figure_size()
            self.canvas.draw()

    def _clear_hover_patches(self):
        """ホバーパッチを安全にクリアする"""
        if self._hover_patches:
            for p in list(self._hover_patches):
                try:
                    self.fig.patches.remove(p)
                except Exception:
                    pass
            self._hover_patches = []
            try:
                self.canvas.draw_idle()
            except Exception:
                pass

    def _on_figure_leave(self, event):
        """マウスがFigureから離れたときにホバーパッチをクリアする"""
        self._clear_hover_patches()

    def set_controller(self, controller):
        """Controller をセットし、イベントハンドラを接続する"""
        self.controller = controller
        try:
            self.canvas.mpl_connect('button_press_event', self._on_press)
            self.canvas.mpl_connect('motion_notify_event', self._on_motion)
            self.canvas.mpl_connect('motion_notify_event', self._on_hover)
            self.canvas.mpl_connect('motion_notify_event', self._on_interactive_move)
            self.canvas.mpl_connect('button_release_event', self._on_release)
            self.canvas.mpl_connect('scroll_event', self._on_scroll)
            self.canvas.mpl_connect('figure_leave_event', self._on_figure_leave)
        except Exception:
            pass

    # --- Interactive features ---

    def toggle_crosshair(self, enabled=None):
        """クロスヘアカーソルの切り替え"""
        if enabled is not None:
            self._crosshair_enabled = enabled
        else:
            self._crosshair_enabled = not self._crosshair_enabled
        if not self._crosshair_enabled:
            self._clear_crosshair()

    def toggle_tooltip(self, enabled=None):
        """データ点ツールチップの切り替え"""
        if enabled is not None:
            self._tooltip_enabled = enabled
        else:
            self._tooltip_enabled = not self._tooltip_enabled
        if not self._tooltip_enabled:
            self._clear_tooltip()

    def _clear_crosshair(self):
        """クロスヘア線を消去"""
        for i, line in enumerate(self._crosshair_lines):
            if line is not None:
                try:
                    line.remove()
                except Exception:
                    pass
                self._crosshair_lines[i] = None
        try:
            self.canvas.draw_idle()
        except Exception:
            pass

    def _clear_tooltip(self):
        """ツールチップを消去"""
        if self._tooltip_annotation is not None:
            try:
                self._tooltip_annotation.remove()
            except Exception:
                pass
            self._tooltip_annotation = None

    def _on_interactive_move(self, event):
        """クロスヘアとツールチップのマウス移動処理"""
        if self._dragging:
            return
        if event.inaxes != self.ax:
            self._clear_crosshair()
            self._clear_tooltip()
            return

        need_draw = False

        # クロスヘアカーソル
        if self._crosshair_enabled and event.xdata is not None and event.ydata is not None:
            # 既存のクロスヘア線を除去
            for i, line in enumerate(self._crosshair_lines):
                if line is not None:
                    try:
                        line.remove()
                    except Exception:
                        pass
                    self._crosshair_lines[i] = None
            self._crosshair_lines[0] = self.ax.axhline(
                y=event.ydata, color='gray', linewidth=0.5, linestyle='--', alpha=0.6)
            self._crosshair_lines[1] = self.ax.axvline(
                x=event.xdata, color='gray', linewidth=0.5, linestyle='--', alpha=0.6)
            need_draw = True

        # データ点ツールチップ
        if self._tooltip_enabled and event.xdata is not None and event.ydata is not None:
            self._clear_tooltip()
            # 最も近いデータ点を探す
            best_dist = float('inf')
            best_xy = None
            best_label = None
            for line in self.ax.get_lines():
                xd = line.get_xdata()
                yd = line.get_ydata()
                if xd is None or yd is None or len(xd) == 0:
                    continue
                try:
                    xd = np.asarray(xd, dtype=float)
                    yd = np.asarray(yd, dtype=float)
                    # データ座標→ピクセル座標でのスクリーン上の距離を計算
                    trans = self.ax.transData
                    pts = trans.transform(np.column_stack([xd, yd]))
                    mouse_pt = trans.transform([[event.xdata, event.ydata]])[0]
                    dists = np.sqrt((pts[:, 0] - mouse_pt[0])**2 + (pts[:, 1] - mouse_pt[1])**2)
                    min_idx = np.argmin(dists)
                    min_dist = dists[min_idx]
                    if min_dist < best_dist:
                        best_dist = min_dist
                        best_xy = (xd[min_idx], yd[min_idx])
                        lbl = line.get_label()
                        best_label = lbl if lbl and not lbl.startswith('_') else None
                except Exception:
                    continue

            # 20ピクセル以内に最近点がある場合にツールチップ表示
            if best_xy is not None and best_dist < 20:
                text = f"({best_xy[0]:.4g}, {best_xy[1]:.4g})"
                if best_label:
                    text = f"{best_label}\\n{text}"
                self._tooltip_annotation = self.ax.annotate(
                    text, xy=best_xy,
                    xytext=(15, 15), textcoords='offset pixels',
                    fontsize=8, color='#333333',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='#ffffcc',
                              edgecolor='#999999', alpha=0.9),
                    arrowprops=dict(arrowstyle='->', color='#999999', lw=0.5),
                    zorder=100
                )
                need_draw = True

        if need_draw:
            try:
                self.canvas.draw_idle()
            except Exception:
                pass

    def _on_scroll(self, event):
        """マウスホイールによるズーム"""
        if event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return

        # ズーム前の状態を保存
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        self._zoom_history.append((xlim, ylim))
        if len(self._zoom_history) > 50:
            self._zoom_history.pop(0)

        # ズーム倍率
        scale = 0.9 if event.button == 'up' else 1.1

        # カーソル位置を中心にズーム
        xc, yc = event.xdata, event.ydata
        new_xlim = [xc - (xc - xlim[0]) * scale, xc + (xlim[1] - xc) * scale]
        new_ylim = [yc - (yc - ylim[0]) * scale, yc + (ylim[1] - yc) * scale]

        self.ax.set_xlim(new_xlim)
        self.ax.set_ylim(new_ylim)
        self.canvas.draw_idle()

    def zoom_reset(self):
        """ズームをリセットして自動スケールに戻す"""
        self.ax.autoscale()
        self.canvas.draw_idle()

    def zoom_undo(self):
        """ズーム履歴を1つ戻す"""
        if self._zoom_history:
            xlim, ylim = self._zoom_history.pop()
            self.ax.set_xlim(xlim)
            self.ax.set_ylim(ylim)
            self.canvas.draw_idle()

    # ---- axis hit-test helpers (shared by _on_hover / _on_press) ----

    def _axis_union_bbox(self, labels, renderer, expand_x=16, expand_y=16):
        """tick label 群の Bbox を結合し、軸付近に少し拡張して返す"""
        b = None
        for lbl in list(labels):
            try:
                tb = lbl.get_window_extent(renderer)
                if b is None:
                    b = tb
                else:
                    b = b.union(tb)
            except Exception:
                continue
        if b is None:
            return None
        x0, y0, x1, y1 = b.x0, b.y0, b.x1, b.y1
        try:
            pos = self.ax.get_position()
            fw = float(self.fig.bbox.width)
            fh = float(self.fig.bbox.height)
            ax_b = Bbox.from_extents(
                pos.x0 * fw, pos.y0 * fh, pos.x1 * fw, pos.y1 * fh)
            x0 = max(x0, ax_b.x0 - expand_x)
            y0 = max(y0, ax_b.y0 - expand_y)
            x1 = min(x1, ax_b.x1 + expand_x)
            y1 = min(y1, ax_b.y1 + expand_y)
        except Exception:
            pass
        return Bbox.from_extents(x0 - expand_x, y0 - expand_y, x1 + expand_x, y1 + expand_y)

    def _axis_line_near(self, evt, hit_px=None):
        """マウス位置が軸線の近く (pixel距離) かどうかを返す (near_x, near_y)"""
        if evt.x is None or evt.y is None:
            return (False, False)
        hp = self.axis_hit_radius if hit_px is None else hit_px
        try:
            p0 = self.ax.transAxes.transform((0.0, 0.0))
            p1 = self.ax.transAxes.transform((1.0, 1.0))
            x0, y0 = p0[0], p0[1]
            x1, y1 = p1[0], p1[1]
            near_x = False
            near_y = False
            if (x0 - hp) <= evt.x <= (x1 + hp):
                if abs(evt.y - y0) <= hp or abs(evt.y - y1) <= hp:
                    near_x = True
            if (y0 - hp) <= evt.y <= (y1 + hp):
                if abs(evt.x - x0) <= hp or abs(evt.x - x1) <= hp:
                    near_y = True
            return (near_x, near_y)
        except Exception:
            return (False, False)

    def _on_hover(self, event):
        """非ドラッグ時のマウス移動でホバー対象を検出し薄い枠を表示する"""
        try:
            if self._dragging:
                return
            if self._updating:
                return
            if event.x is None or event.y is None:
                # clear hover
                self._clear_hover_patches()
                return

            renderer = self.fig.canvas.get_renderer()
            candidates = []

            # check static text artists (title, xlabel, ylabel)
            for k, ta in list(self.static_text_artists.items()):
                try:
                    bbox = ta.get_window_extent(renderer)
                    # expand detection area more (wider hit area)
                    ex = bbox.expanded(1.4, 1.4)
                    if ex.contains(event.x, event.y):
                        candidates.append((k, bbox))
                        continue
                    # distance to center
                    cx = (bbox.x0 + bbox.x1) / 2.0
                    cy = (bbox.y0 + bbox.y1) / 2.0
                    d = ((event.x - cx) ** 2 + (event.y - cy) ** 2) ** 0.5
                    if d < 40:
                        candidates.append((k, bbox))
                except Exception:
                    continue

            # check custom text artists
            for k, ta in list(self.text_artists.items()):
                try:
                    bbox = ta.get_window_extent(renderer)
                    # expand detection area more (wider hit area)
                    ex = bbox.expanded(1.4, 1.4)
                    if ex.contains(event.x, event.y):
                        candidates.append((k, bbox))
                        continue
                    # distance to center
                    cx = (bbox.x0 + bbox.x1) / 2.0
                    cy = (bbox.y0 + bbox.y1) / 2.0
                    d = ((event.x - cx) ** 2 + (event.y - cy) ** 2) ** 0.5
                    if d < 40:
                        candidates.append((k, bbox))
                except Exception:
                    continue

            # legend bbox
            if self.legend_artist is not None:
                try:
                    lbbox = self.legend_artist.get_window_extent(renderer)
                    if lbbox.contains(event.x, event.y):
                        candidates.append(('legend', lbbox))
                except Exception:
                    pass

            # axis area (tick labels + small axis vicinity) - treat nearby tick region as one target
            try:
                xb = self._axis_union_bbox(
                    self.ax.get_xticklabels(), renderer, expand_x=16, expand_y=16)
                yb = self._axis_union_bbox(
                    self.ax.get_yticklabels(), renderer, expand_x=16, expand_y=16)
                if xb is not None:
                    try:
                        if xb.x0 <= event.x <= xb.x1 and xb.y0 <= event.y <= xb.y1:
                            candidates.append(('xticks', xb))
                    except Exception:
                        pass
                if yb is not None:
                    try:
                        if yb.x0 <= event.x <= yb.x1 and yb.y0 <= event.y <= yb.y1:
                            candidates.append(('yticks', yb))
                    except Exception:
                        pass
            except Exception:
                pass

            # If not hitting ticklabel bbox, also consider proximity to axis lines (in pixels)
            try:
                nx, ny = self._axis_line_near(event)
                if nx:
                    try:
                        # build thin bbox around axis in pixels
                        p0 = self.ax.transAxes.transform((0.0, 0.0))
                        p1 = self.ax.transAxes.transform((1.0, 1.0))
                        ax_bbox = Bbox.from_extents(p0[0] - self.axis_hit_radius, p0[1] - self.axis_hit_radius,
                                                    p1[0] + self.axis_hit_radius, p0[1] + self.axis_hit_radius)
                        candidates.append(('xticks', ax_bbox))
                    except Exception:
                        pass
                if ny:
                    try:
                        p0 = self.ax.transAxes.transform((0.0, 0.0))
                        p1 = self.ax.transAxes.transform((1.0, 1.0))
                        ay_bbox = Bbox.from_extents(p0[0] - self.axis_hit_radius, p0[1] - self.axis_hit_radius,
                                                    p0[0] + self.axis_hit_radius, p1[1] + self.axis_hit_radius)
                        candidates.append(('yticks', ay_bbox))
                    except Exception:
                        pass
            except Exception:
                pass

            # remove old hover patches
            self._clear_hover_patches()

            # add patches for candidates (draw hover patches on top)
            fw = float(self.fig.bbox.width)
            fh = float(self.fig.bbox.height)
            for name, bbox in candidates:
                try:
                    x0 = bbox.x0 / fw
                    y0 = bbox.y0 / fh
                    w = bbox.width / fw
                    h = bbox.height / fh
                    # rectangle in figure coordinates
                    # use a distinctive style for axis-area hover
                    if name in ('xticks', 'yticks'):
                        rect = mpatches.Rectangle((x0, y0), w, h, transform=self.fig.transFigure,
                                                  edgecolor='gray', facecolor='none', linewidth=0.8, alpha=0.9, zorder=50)
                    else:
                        rect = mpatches.Rectangle((x0, y0), w, h, transform=self.fig.transFigure,
                                                  edgecolor='black', facecolor='none', linewidth=1.2, alpha=0.95, zorder=10)
                    self.fig.patches.append(rect)
                    self._hover_patches.append(rect)
                except Exception:
                    continue

            if candidates:
                self.canvas.draw_idle()
            else:
                # ensure cleared
                self._clear_hover_patches()
        except Exception:
            pass

    def _on_press(self, event):
        try:
            # forward click to controller for any other processing
            try:
                if self.controller and hasattr(self.controller, 'on_canvas_click'):
                    self.controller.on_canvas_click(event)
            except Exception:
                pass
            if event.x is None or event.y is None:
                return
            renderer = self.fig.canvas.get_renderer()

            # Priority 1: Check static text artists (title, xlabel, ylabel)
            for k, ta in list(self.static_text_artists.items()):
                try:
                    bbox = ta.get_window_extent(renderer)
                    # expand detection area (wider hit area)
                    ex = bbox.expanded(1.4, 1.4)
                    if ex.contains(event.x, event.y):
                        self._dragging = True
                        self._drag_target = ('text', k)
                        self._last_xy = (event.x, event.y)
                        self._drag_start_xy = (event.x, event.y)
                        cfg = self.controller.config_manager.get_config(k) or {
                        }
                        self._drag_start_config = {
                            'x': cfg.get('x', 50),
                            'y': cfg.get('y', 50)
                        }
                        return
                    # distance to center
                    cx = (bbox.x0 + bbox.x1) / 2.0
                    cy = (bbox.y0 + bbox.y1) / 2.0
                    d = ((event.x - cx) ** 2 + (event.y - cy) ** 2) ** 0.5
                    if d < 40:
                        self._dragging = True
                        self._drag_target = ('text', k)
                        self._last_xy = (event.x, event.y)
                        self._drag_start_xy = (event.x, event.y)
                        cfg = self.controller.config_manager.get_config(k) or {
                        }
                        self._drag_start_config = {
                            'x': cfg.get('x', 50),
                            'y': cfg.get('y', 50)
                        }
                        return
                except Exception:
                    continue

            # Priority 2: Check custom text artists
            for k, ta in list(self.text_artists.items()):
                try:
                    bbox = ta.get_window_extent(renderer)
                    if bbox.contains(event.x, event.y):
                        self._dragging = True
                        self._drag_target = ('text', k)
                        self._last_xy = (event.x, event.y)
                        self._drag_start_xy = (event.x, event.y)
                        cfg = self.controller.config_manager.get_config(k) or {
                        }
                        self._drag_start_config = {
                            'x': cfg.get('x', 50),
                            'y': cfg.get('y', 50)
                        }
                        return
                except Exception:
                    continue

            # Priority 3: Check legend bbox for dragging
            if self.legend_artist is not None:
                try:
                    lbbox = self.legend_artist.get_window_extent(renderer)
                    if lbbox.contains(event.x, event.y):
                        self._dragging = True
                        self._drag_target = ('legend', None)
                        self._last_xy = (event.x, event.y)
                        self._drag_start_xy = (event.x, event.y)
                        # ドラッグ開始時の凡例位置を保存
                        # config に x/y が未設定の場合、実際の描画位置から逆算
                        lc = self.controller.config_manager.get_config(
                            'legend') or {}
                        if 'x' in lc and 'y' in lc:
                            start_x = lc['x']
                            start_y = lc['y']
                        else:
                            # bbox_to_anchor が未設定 → 実際の描画位置から figure 座標を得る
                            inv = self.fig.transFigure.inverted()
                            # 凡例の中心をfigure座標に変換
                            cx = (lbbox.x0 + lbbox.x1) / 2.0
                            cy = (lbbox.y0 + lbbox.y1) / 2.0
                            fx, fy = inv.transform((cx, cy))
                            start_x = fx * 100.0
                            # 凡例の config y は反転して使われる (by = 1.0 - y/100)
                            start_y = (1.0 - fy) * 100.0
                        self._drag_start_config = {
                            'x': start_x,
                            'y': start_y
                        }
                        # 凡例が選択されたことをエディタパネルに通知
                        if self.controller and hasattr(self.controller, 'main_window'):
                            ep = self.controller.main_window.editor_panel
                            ep.element_var.set('legend')
                            ep.refresh_property_list()
                        return
                except Exception:
                    pass

            # Priority 4: Check for axis click (xticks/yticks) with selection capability
            try:
                xb = self._axis_union_bbox(
                    self.ax.get_xticklabels(), renderer, expand_x=16, expand_y=16)
                yb = self._axis_union_bbox(
                    self.ax.get_yticklabels(), renderer, expand_x=16, expand_y=16)
                try:
                    pos = self.ax.get_position()
                    fw = float(self.fig.bbox.width)
                    fh = float(self.fig.bbox.height)
                    ax_b = Bbox.from_extents(
                        pos.x0 * fw, pos.y0 * fh, pos.x1 * fw, pos.y1 * fh)
                    xb_full = Bbox.from_extents(
                        ax_b.x0 - 16, xb.y0 - 16, ax_b.x1 + 16, xb.y1 + 16) if xb is not None else None
                    yb_full = Bbox.from_extents(
                        yb.x0 - 16, ax_b.y0 - 16, yb.x1 + 16, ax_b.y1 + 16) if yb is not None else None
                except Exception:
                    xb_full = xb
                    yb_full = yb

                if xb_full is not None:
                    try:
                        if xb_full.x0 <= event.x <= xb_full.x1 and xb_full.y0 <= event.y <= xb_full.y1:
                            if self.controller and hasattr(self.controller, 'main_window'):
                                ep = self.controller.main_window.editor_panel
                                ep.element_var.set('xticks')
                                ep.refresh_property_list()
                                try:
                                    self.controller.refresh_all()
                                except Exception:
                                    pass
                            return
                    except Exception:
                        pass

                if yb_full is not None:
                    try:
                        if yb_full.x0 <= event.x <= yb_full.x1 and yb_full.y0 <= event.y <= yb_full.y1:
                            if self.controller and hasattr(self.controller, 'main_window'):
                                ep = self.controller.main_window.editor_panel
                                ep.element_var.set('yticks')
                                ep.refresh_property_list()
                                try:
                                    self.controller.refresh_all()
                                except Exception:
                                    pass
                            return
                    except Exception:
                        pass

                # If not inside ticklabel bboxes, also detect proximity to axis lines
                try:
                    nxp, nyp = self._axis_line_near(event)
                    if nxp:
                        if self.controller and hasattr(self.controller, 'main_window'):
                            ep = self.controller.main_window.editor_panel
                            ep.element_var.set('xticks')
                            ep.refresh_property_list()
                            try:
                                self.controller.refresh_all()
                            except Exception:
                                pass
                        return
                    if nyp:
                        if self.controller and hasattr(self.controller, 'main_window'):
                            ep = self.controller.main_window.editor_panel
                            ep.element_var.set('yticks')
                            ep.refresh_property_list()
                            try:
                                self.controller.refresh_all()
                            except Exception:
                                pass
                        return
                except Exception:
                    pass

            except Exception:
                pass
        except Exception:
            pass

    def _on_motion(self, event):
        if not self._dragging or self._drag_target is None:
            return
        try:
            if event.x is None or event.y is None:
                return

            # figure 座標変換を使って正確にピクセル→0-1 座標を計算
            inv = self.fig.transFigure.inverted()
            start_fig = inv.transform(self._drag_start_xy)
            cur_fig = inv.transform((event.x, event.y))

            # figure 座標 (0-1) での移動量を 0-100 スケールに変換
            ddx = (cur_fig[0] - start_fig[0]) * 100.0
            ddy = (cur_fig[1] - start_fig[1]) * 100.0

            typ, key = self._drag_target

            if typ == 'text' and key:
                if not self._drag_start_config:
                    return
                # テキスト: config x/y は figure 座標と同じ向き (y が大きい = 上)
                newx = self._drag_start_config['x'] + ddx
                newy = self._drag_start_config['y'] + ddy
                self.controller.config_manager.update_config(key, 'x', newx)
                self.controller.config_manager.update_config(key, 'y', newy)
                self.controller.refresh_all()
            elif typ == 'legend':
                if not self._drag_start_config:
                    return
                # 凡例: config y は反転 (by = 1.0 - y/100) なので ddy を負にする
                nx = self._drag_start_config['x'] + ddx
                ny = self._drag_start_config['y'] - ddy
                self.controller.config_manager.update_config('legend', 'x', nx)
                self.controller.config_manager.update_config('legend', 'y', ny)
                self.controller.refresh_all()
        except Exception as e:
            pass

    def _on_release(self, event):
        self._dragging = False
        self._drag_target = None
        self._last_xy = (0, 0)
        self._drag_start_xy = (0, 0)
        self._drag_start_config = {}

    def get_widget(self):
        """Tkinterのウィジェット本体を返します"""
        return self.canvas_widget

    def connect_click(self, callback):
        """Matplotlib のクリックイベントをコントローラに渡す。
        コールバックは matplotlib イベントオブジェクトを受け取ること。
        """
        try:
            # FigureCanvasTkAgg の mpl_connect を使う
            self.canvas.mpl_connect('button_press_event', callback)
        except Exception:
            # 失敗しても無視（古い実装やテスト時）
            pass

    def save_image(self, file_path, dpi=300, transparent=False, bbox_inches=None):
        """現在のグラフを画像として保存

        Args:
            file_path (str): 出力ファイルパス（拡張子でフォーマットを推定）
            dpi (int): 解像度
            transparent (bool): PNG出力時に背景を透過させるか
        """
        try:
            # matplotlib は format を拡張子から自動判定する
            if bbox_inches:
                self.fig.savefig(
                    file_path, dpi=dpi, transparent=transparent, bbox_inches=bbox_inches)
            else:
                self.fig.savefig(file_path, dpi=dpi, transparent=transparent)
        except TypeError:
            # もし transparent がサポートされないフォーマットなら無視して再試行
            if bbox_inches:
                self.fig.savefig(file_path, dpi=dpi, bbox_inches=bbox_inches)
            else:
                self.fig.savefig(file_path, dpi=dpi)
