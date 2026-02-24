# -*- coding: utf-8 -*-
import json
import os
from pathlib import Path
from graphite.core.config_manager import deep_copy


class StyleManager:
    """Graph style settings management class.

    NOTE: 現在アプリ本体では未使用。将来のスタイルテンプレート機能向けに保持。
    """

    def __init__(self):
        self.current_style = {}
        self.default_style = self._load_default_style()
        self.current_style = deep_copy(self.default_style)

    def _load_default_style(self):
        """Load default style from JSON file"""
        current_dir = Path(__file__).parent
        project_root = current_dir.parent.parent
        style_file = project_root / "assets" / "template" / "default_style.json"

        if style_file.exists():
            try:
                with open(style_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load style file {style_file}: {e}")

        return self._get_fallback_style()

    def _get_fallback_style(self):
        """Fallback default style"""
        return {
            "figure": {
                "figsize": [12, 9],
                "dpi": 100
            },
            "font": {
                "family": "Times New Roman",
                "base_size": 35
            },
            "axes": {
                "linewidth": 1.5,
                "xlabel_offset": 10,
                "ylabel_offset": 10
            },
            "ticks": {
                "major": {
                    "length": 10,
                    "width": 2,
                    "pad": 10
                },
                "minor": {
                    "length": 6,
                    "width": 1.5
                }
            },
            "colors": {
                "colormap": "viridis",
                "vmin": 0,
                "vmax": 0.8
            },
            "markers": ["o", "s", "^", "D"],
            "legend": {
                "fontsize_offset": -10,
                "location": "upper right",
                "ncol": 1,
                "frameon": True,
                "edgecolor": "black",
                "linewidth": 1.5
            },
            "spines": {
                "linewidth": 2
            }
        }

    def load_style(self, file_path):
        """Load style from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                custom_style = json.load(f)
                self.current_style = self._merge_styles(
                    self.default_style, custom_style
                )
                return True
        except Exception as e:
            print(f"Error loading style: {e}")
            return False

    def save_style(self, file_path):
        """Save current style to file"""
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.current_style, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving style: {e}")
            return False

    def get_style(self, key_path=None):
        """Get style setting by path notation (e.g., 'font.family')"""
        if key_path is None:
            return self.current_style

        keys = key_path.split('.')
        value = self.current_style
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None
        return value

    def set_style(self, key_path, value):
        """Set style value"""
        keys = key_path.split('.')
        current = self.current_style

        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]

        current[keys[-1]] = value

    def _merge_styles(self, default, custom):
        """Merge default and custom styles"""
        result = deep_copy(default)
        self._recursive_update(result, custom)
        return result

    def _recursive_update(self, d, u):
        """Recursively update dictionary"""
        for k, v in u.items():
            if isinstance(v, dict):
                d[k] = self._recursive_update(
                    d.get(k, {}), v
                )
            else:
                d[k] = v
        return d
