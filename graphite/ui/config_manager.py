import json
import os


class ConfigManager:
    def __init__(self):
        # 0-100相対座標を基準としたデフォルト設定
        self.default_config = {
            "title": {"text": "Graph Title", "x": 50, "y": 95, "size": 16, "color": "#000000", "font": "Arial", "weight": "bold"},
            "xlabel": {"text": "X Axis Label", "x": 50, "y": 8, "size": 12, "color": "#000000", "font": "Arial", "weight": "normal"},
            "ylabel": {"text": "Y Axis Label", "x": 8, "y": 50, "size": 12, "color": "#000000", "font": "Arial", "weight": "normal", "rotation": 90},
            "plot": {
                "color": "#1f77b4",
                "width": 2.0,
                "start_row": 0,
                "end_row": -1,
                "x_file": "",  # 追加
                "x_col": "",
                "y_file": "",  # 追加
                "y_col": ""
            },
            "canvas": {"grid": True, "facecolor": "#ffffff"}
        }
        self.current_config = self.default_config.copy()

    def get_config(self, element=None):
        """全設定、または特定要素（title等）の設定を取得"""
        if element:
            return self.current_config.get(element, {})
        return self.current_config

    def update_config(self, element, key, value):
        """特定の設定値を更新"""
        if element in self.current_config:
            self.current_config[element][key] = value

    def save_project(self, file_path):
        """現在の全設定をプロジェクトファイルとして保存"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.current_config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            raise Exception(f"プロジェクト保存失敗: {e}")

    def load_project(self, file_path):
        """設定ファイルから読み込み"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                self.current_config.update(loaded)
        except Exception as e:
            raise Exception(f"プロジェクト読込失敗: {e}")

    def save_template(self, file_path):
        # スタイル（テンプレート）としての保存も、基本はプロジェクト保存と同じロジック
        self.save_project(file_path)

    def load_template(self, file_path):
        self.load_project(file_path)
