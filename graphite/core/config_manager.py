import json
import os


def deep_copy(obj):
    """再帰的に辞書やリストを深くコピーするユーティリティ関数"""
    if isinstance(obj, dict):
        return {k: deep_copy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [deep_copy(item) for item in obj]
    else:
        return obj


def coerce_value(value):
    """文字列を可能なら数値/真偽値に変換するユーティリティ関数"""
    if not isinstance(value, str):
        return value
    s = value.strip()
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    try:
        return int(s)
    except Exception:
        try:
            return float(s)
        except Exception:
            return s


class ConfigManager:
    MAX_UNDO = 50

    def __init__(self):
        # デフォルト設定の定義
        self.default_config = {
            "title": {"text": "Title", "x": 50, "y": 95, "size": 16, "color": "#000000", "font": "Arial", "weight": "bold"},
            "xlabel": {"text": "X Axis", "x": 50, "y": 8, "size": 12, "color": "#000000", "font": "Arial", "weight": "normal"},
            "ylabel": {"text": "Y Axis", "x": 8, "y": 50, "size": 12, "color": "#000000", "font": "Arial", "weight": "normal", "rotation": 90},
            "plot": {"color": "#1f77b4", "width": 2.0, "start_row": 0, "end_row": -1, "x_col": "", "y_col": [], "label": "", "colormap": "tab10"},
            "plots": [],  # Multiple plots support
            "xticks": {"min": None, "max": None, "step": None, "minor": None, "visible": True, "per_data": True,
                       "direction": "in", "labelsize": 10, "scale": "linear", "format": "plain"},
            "yticks": {"min": None, "max": None, "step": None, "minor": None, "visible": True, "per_data": True,
                       "direction": "in", "labelsize": 10, "scale": "linear", "format": "plain"},
            "xticks_data": {},
            "yticks_data": {},
            "canvas": {"grid": True, "facecolor": "#ffffff",
                       "spine_top": True, "spine_right": True, "spine_left": True, "spine_bottom": True,
                       "spine_width": 1.0, "figwidth": 6.0, "figheight": 5.0},
            "legend": {"show": False, "location": "best", "fontsize": 10},
            "annotations": [],  # List of annotation dicts (arrow, hline, vline)
            # カスタムテキスト要素は動的に追加される（例: text_1）
        }
        self.current_config = deep_copy(self.default_config)
        # Undo/Redo stacks
        self._undo_stack = []
        self._redo_stack = []

    # --- Undo / Redo ---
    def save_undo(self):
        """現在の設定をUndoスタックに保存"""
        self._undo_stack.append(deep_copy(self.current_config))
        if len(self._undo_stack) > self.MAX_UNDO:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self):
        """Undoを実行 (前の状態に戻す)"""
        if self._undo_stack:
            self._redo_stack.append(deep_copy(self.current_config))
            self.current_config = self._undo_stack.pop()
            return True
        return False

    def redo(self):
        """Redoを実行 (やり直し)"""
        if self._redo_stack:
            self._undo_stack.append(deep_copy(self.current_config))
            self.current_config = self._redo_stack.pop()
            return True
        return False

    def can_undo(self):
        return len(self._undo_stack) > 0

    def can_redo(self):
        return len(self._redo_stack) > 0

    def add_element(self, key, config_dict):
        """新しい編集要素を設定に追加する（例: 'text_1'）"""
        if key in self.current_config:
            raise Exception(f"Element {key} already exists")
        self.save_undo()
        self.current_config[key] = config_dict

    def remove_element(self, key):
        """設定から要素を削除する"""
        if key in self.current_config:
            self.save_undo()
            del self.current_config[key]

    # --- Plot 管理（複数プロット対応）---
    def get_plots(self):
        """すべてのプロット定義を取得"""
        return self.current_config.get('plots', [])

    def get_plot(self, index):
        """指定インデックスのプロット定義を取得"""
        plots = self.get_plots()
        if 0 <= index < len(plots):
            return plots[index]
        return None

    def add_plot(self, x_file="", y_file="", x_col="", y_col=None, label=""):
        """新規プロット定義を追加"""
        if 'plots' not in self.current_config:
            self.current_config['plots'] = []

        plot_def = {
            "x_file": x_file,
            "y_file": y_file,
            "x_col": x_col,
            "y_col": y_col or [],
            "label": label,
            "color": "#1f77b4",
            "width": 2.0,
            "linestyle": "-",
            "marker": "None",
            "colormap": "tab10",
            "is_locked": False
        }
        self.current_config['plots'].append(plot_def)
        return len(self.current_config['plots']) - 1  # Return index

    def remove_plot(self, index):
        """プロット定義を削除"""
        plots = self.current_config.get('plots', [])
        if 0 <= index < len(plots):
            plots.pop(index)
            return True
        return False

    def update_plot(self, index, key, value):
        """プロット定義の特定キーを更新"""
        plot = self.get_plot(index)
        if plot is not None:
            plot[key] = value
            return True
        return False

    # --- Series 管理 ---
    def get_series(self):
        return self.current_config.get('series', [])

    def add_series(self, label=None, visible=True):
        if 'series' not in self.current_config:
            self.current_config['series'] = []
        label = label or f"Series {len(self.current_config['series'])+1}"
        self.current_config['series'].append(
            {'label': label, 'visible': visible})

    def remove_series(self, index):
        if 'series' in self.current_config and 0 <= index < len(self.current_config['series']):
            self.current_config['series'].pop(index)

    def update_series(self, index, key, value):
        if 'series' in self.current_config and 0 <= index < len(self.current_config['series']):
            self.current_config['series'][index][key] = value

    def get_config(self, element=None):
        """全設定、または特定要素（title等）の設定を取得"""
        if element:
            return self.current_config.get(element, {})
        return self.current_config

    def update_config(self, element, key, value):
        """特定の値を更新（例：element='title', key='x', value=55）"""
        if element in self.current_config:
            self.current_config[element][key] = coerce_value(value)

    # --- Annotation management ---
    def get_annotations(self):
        """全アノテーションを取得"""
        return self.current_config.get('annotations', [])

    def add_annotation(self, anno_dict):
        """アノテーションを追加"""
        self.save_undo()
        if 'annotations' not in self.current_config:
            self.current_config['annotations'] = []
        self.current_config['annotations'].append(anno_dict)
        return len(self.current_config['annotations']) - 1

    def remove_annotation(self, index):
        """アノテーションを削除"""
        annos = self.current_config.get('annotations', [])
        if 0 <= index < len(annos):
            self.save_undo()
            annos.pop(index)
            return True
        return False

    def update_annotation(self, index, key, value):
        """アノテーションの値を更新"""
        annos = self.current_config.get('annotations', [])
        if 0 <= index < len(annos):
            annos[index][key] = coerce_value(value)
            return True
        return False

    def save_project(self, file_path):
        """現在の全設定（プロジェクト）を .graphite ファイルとして保存"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.current_config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            raise Exception(f"プロジェクトの保存に失敗しました: {e}")

    def load_project(self, file_path):
        """ .graphite ファイルから設定を読み込む """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                # loaded may be either a project dict {"config": {...}, "files": [...]}
                # or an older format where configuration keys are at top-level.
                self.merge_from_project(loaded)
        except Exception as e:
            raise Exception(f"プロジェクトの読み込みに失敗しました: {e}")

    def _deep_merge(self, base, new):
        """再帰的に辞書をマージする。newの値で上書きし、ネスト辞書は再帰的に統合する。"""
        if not isinstance(base, dict) or not isinstance(new, dict):
            return deep_copy(new)
        for k, v in new.items():
            if k in base and isinstance(base[k], dict) and isinstance(v, dict):
                base[k] = self._deep_merge(base[k], v)
            else:
                base[k] = deep_copy(v)
        return base

    def merge_from_project(self, proj_dict):
        """プロジェクトファイルの内容を柔軟に現在設定にマージする。

        - proj_dict が {'config': {...}, ...} の場合はその中身をマージ
        - そうでなければ proj_dict 全体を設定としてマージ
        - 配列/リストは上書きする（例: series 等）
        """
        if not isinstance(proj_dict, dict):
            return

        # If project wrapper exists, extract config
        cfg = None
        if 'config' in proj_dict and isinstance(proj_dict.get('config'), dict):
            cfg = proj_dict.get('config')
        else:
            # legacy or flattened project - treat top-level keys as config
            # but avoid merging 'files' list into config
            cfg = {k: v for k, v in proj_dict.items() if k != 'files'}

        # Merge into current_config using deep merge
        try:
            self.current_config = self._deep_merge(
                deep_copy(self.current_config), cfg)
        except Exception:
            # Fallback: simple update
            try:
                self.current_config.update(cfg)
            except Exception:
                pass

    def save_template(self, file_path):
        """
        見た目に関する設定（スタイル）だけを保存。
        プロットするカラム名などのデータ依存情報は除外することも可能です。
        """
        # 今回はシンプルに全設定をスタイルとして保存
        self.save_project(file_path)

    def load_template(self, file_path):
        """ スタイルテンプレート（JSON）を読み込んで適用 """
        self.load_project(file_path)

    def reset_to_default(self):
        """設定を初期状態に戻す"""
        self.save_undo()
        self.current_config = deep_copy(self.default_config)
