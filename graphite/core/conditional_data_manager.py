"""
条件付きデータ（複数条件列 + 複数結果列）を処理するモジュール。

data.csv のような構造:
  条件列1, 条件列2, ..., 結果列1, 結果列2, ...
を読み込み、ユーザーが指定した X軸列・Y軸列・グループ化列 に基づいて
プロット用のデータ系列を自動生成する。
"""

import pandas as pd
import numpy as np
import re
from itertools import product
from typing import Optional


class ConditionalDataManager:
    """条件付きデータを管理し、プロット用系列を生成するクラス。"""

    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.file_path: Optional[str] = None
        self._numeric_columns: list = []
        self._categorical_columns: list = []

    def load_csv(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        CSVファイルを読み込み、列の型を自動判定する。

        Parameters
        ----------
        file_path : str
            CSVファイルのパス
        **kwargs : dict
            pd.read_csv に渡す追加引数

        Returns
        -------
        pd.DataFrame
            読み込んだデータフレーム
        """
        self.file_path = file_path
        self.df = pd.read_csv(file_path, **kwargs)
        self._classify_columns()
        return self.df

    def set_dataframe(self, df: pd.DataFrame):
        """外部で作成した DataFrame を直接セットする。"""
        self.df = df.copy()
        self._classify_columns()

    def _classify_columns(self):
        """列を数値列とカテゴリカル列に自動分類する。"""
        self._numeric_columns = []
        self._categorical_columns = []

        for col in self.df.columns:
            # 数値に変換を試みる
            converted = pd.to_numeric(self.df[col], errors='coerce')
            non_null_ratio = converted.notna().sum() / len(self.df)

            if non_null_ratio >= 0.8:
                # 80%以上が数値に変換可能なら数値列とみなす
                self._numeric_columns.append(col)
            else:
                self._categorical_columns.append(col)

    @property
    def numeric_columns(self) -> list:
        """数値列のリストを返す。"""
        return list(self._numeric_columns)

    @property
    def categorical_columns(self) -> list:
        """カテゴリカル列のリストを返す。"""
        return list(self._categorical_columns)

    @property
    def all_columns(self) -> list:
        """全列のリストを返す。"""
        if self.df is None:
            return []
        return list(self.df.columns)

    def get_unique_values(self, column: str) -> list:
        """指定列のユニーク値を返す。"""
        if self.df is None or column not in self.df.columns:
            return []
        return sorted(self.df[column].dropna().unique().tolist(),
                       key=lambda x: (isinstance(x, str), x))

    def generate_series(
        self,
        x_column: str,
        y_column: str,
        group_columns: list,
        sort_x: bool = True,
        x_mapping: Optional[dict] = None,
    ) -> list:
        """
        グループ化列の組み合わせごとにプロット用データ系列を生成する。

        Parameters
        ----------
        x_column : str
            X軸に使用する列名
        y_column : str
            Y軸に使用する列名
        group_columns : list[str]
            グループ化に使用する列名のリスト
        sort_x : bool
            X軸の値でソートするかどうか
        x_mapping : dict, optional
            X軸の値を数値に変換するマッピング
            例: {"f75": 75, "f100": 100, "f150": 150}
            None の場合はそのまま使用

        Returns
        -------
        list[dict]
            各系列の情報を格納した辞書のリスト。
            各辞書は以下のキーを持つ:
            - "label": str  系列のラベル（凡例用）
            - "x": list     X軸の値
            - "y": list     Y軸の値
            - "group_values": dict  グループ化列の値
        """
        if self.df is None:
            return []

        series_list = []

        if not group_columns:
            # グループ化なし: 全データを1系列として返す
            subset = self.df[[x_column, y_column]].dropna()
            x_vals = subset[x_column].tolist()
            y_vals = subset[y_column].tolist()

            if x_mapping:
                x_vals = [x_mapping.get(v, v) for v in x_vals]

            if sort_x:
                pairs = sorted(zip(x_vals, y_vals), key=lambda p: p[0])
                x_vals, y_vals = zip(*pairs) if pairs else ([], [])

            series_list.append({
                "label": y_column,
                "x": list(x_vals),
                "y": list(y_vals),
                "group_values": {},
            })
        else:
            # 各グループ化列のユニーク値を取得
            unique_vals = {
                col: self.get_unique_values(col) for col in group_columns
            }

            # 全組み合わせを生成
            combinations = list(product(
                *[unique_vals[col] for col in group_columns]))

            for combo in combinations:
                # この組み合わせに該当するデータを抽出
                mask = pd.Series(True, index=self.df.index)
                for col, val in zip(group_columns, combo):
                    mask &= (self.df[col] == val)

                subset = self.df.loc[mask, [x_column, y_column]].dropna()

                if subset.empty:
                    continue

                x_vals = subset[x_column].tolist()
                y_vals = subset[y_column].tolist()

                if x_mapping:
                    x_vals = [x_mapping.get(v, v) for v in x_vals]

                if sort_x:
                    try:
                        pairs = sorted(
                            zip(x_vals, y_vals), key=lambda p: p[0])
                        x_vals, y_vals = zip(*pairs) if pairs else ([], [])
                    except TypeError:
                        pass  # ソートできない場合はそのまま

                # ラベル生成
                label_parts = [str(v) for v in combo]
                label = ", ".join(label_parts)

                group_dict = dict(zip(group_columns, combo))

                series_list.append({
                    "label": label,
                    "x": list(x_vals),
                    "y": list(y_vals),
                    "group_values": group_dict,
                })

        return series_list

    def suggest_x_mapping(self, column: str) -> Optional[dict]:
        """
        カテゴリカル列に対して、数値へのマッピングを推測する。

        "f75" -> 75, "f100" -> 100 のようなパターンを検出する。
        推測できない場合は None を返す。

        Parameters
        ----------
        column : str
            対象列名

        Returns
        -------
        dict or None
            値 -> 数値のマッピング辞書。推測できない場合は None。
        """
        values = self.get_unique_values(column)
        if not values:
            return None

        # すべて数値ならマッピング不要
        all_numeric = True
        for v in values:
            try:
                float(v)
            except (ValueError, TypeError):
                all_numeric = False
                break
        if all_numeric:
            return None

        mapping = {}
        for v in values:
            s = str(v)
            # 文字列から数値部分を抽出
            numbers = re.findall(r'[-+]?\d*\.?\d+', s)
            if len(numbers) == 1:
                mapping[v] = float(numbers[0])
            else:
                return None  # 一貫したパターンがなければ諦める

        return mapping if mapping else None

    def get_data_summary(self) -> dict:
        """
        読み込んだデータの要約情報を返す。

        Returns
        -------
        dict
            データの要約情報
        """
        if self.df is None:
            return {"loaded": False}

        return {
            "loaded": True,
            "file_path": self.file_path,
            "shape": self.df.shape,
            "columns": self.all_columns,
            "numeric_columns": self.numeric_columns,
            "categorical_columns": self.categorical_columns,
            "unique_counts": {
                col: len(self.get_unique_values(col))
                for col in self.all_columns
            },
        }

    def generate_plot_definitions(
        self,
        x_column: str,
        y_column: str,
        group_columns: list,
        x_mapping: Optional[dict] = None,
        color_column: Optional[str] = None,
        marker_column: Optional[str] = None,
        marker_fill_map: Optional[dict] = None,
    ) -> list:
        """
        条件付きデータから、Graphite の plots 配列互換の
        プロット定義リストを生成する。

        これにより既存の描画パイプラインにそのまま渡せる。

        Parameters
        ----------
        x_column : str
        y_column : str
        group_columns : list[str]
        x_mapping : dict, optional
        color_column : str, optional
            色分けに使う列名
        marker_column : str, optional
            マーカー種別の分けに使う列名
        marker_fill_map : dict, optional
            マーカー列の値→塗りつぶしスタイルのマッピング
            例: {"single": "none", "multi": "full"}

        Returns
        -------
        list[dict]
            Graphite plots 配列互換の辞書リスト
        """
        series_list = self.generate_series(
            x_column, y_column, group_columns,
            sort_x=True, x_mapping=x_mapping,
        )

        if not series_list:
            return []

        # 色パレット（論文向けの区別しやすい色）
        color_palette = [
            '#4B0082',  # indigo
            '#006400',  # darkgreen
            '#00008B',  # darkblue
            '#8B0000',  # darkred
            '#FF8C00',  # darkorange
            '#008B8B',  # darkcyan
            '#800080',  # purple
            '#2F4F4F',  # darkslategray
            '#B8860B',  # darkgoldenrod
            '#556B2F',  # darkolivegreen
        ]

        marker_types = ['o', 's', '^', 'D', 'v', '>', '<', 'p', 'h', '*']

        # 色分け / マーカー分け列のユニーク値を収集
        color_values = []
        marker_values = []

        if color_column and color_column in group_columns:
            color_values = sorted(set(
                s["group_values"].get(color_column)
                for s in series_list
                if color_column in s["group_values"]
            ), key=lambda x: (isinstance(x, str), x))

        if marker_column and marker_column in group_columns:
            marker_values = sorted(set(
                s["group_values"].get(marker_column)
                for s in series_list
                if marker_column in s["group_values"]
            ), key=lambda x: (isinstance(x, str), x))

        plot_defs = []
        for i, series in enumerate(series_list):
            gv = series["group_values"]

            # 色の決定
            if color_values:
                val = gv.get(color_column)
                idx = color_values.index(val) if val in color_values else 0
                color = color_palette[idx % len(color_palette)]
            else:
                color = color_palette[i % len(color_palette)]

            # マーカーの決定
            if marker_values:
                val = gv.get(marker_column)
                idx = marker_values.index(val) if val in marker_values else 0
                marker = marker_types[idx % len(marker_types)]
            else:
                marker = marker_types[i % len(marker_types)]

            # マーカー塗りつぶしの決定
            mfc = color  # デフォルト: 塗りつぶし
            if marker_fill_map and marker_column:
                fill_val = gv.get(marker_column)
                fill_style = marker_fill_map.get(fill_val, "full")
                if fill_style == "none":
                    mfc = "none"

            plot_def = {
                "x_data": series["x"],
                "y_data": series["y"],
                "label": series["label"],
                "color": color,
                "width": 1.5,
                "linestyle": "-",
                "marker": marker,
                "marker_size": 8,
                "marker_facecolor": mfc,
                "marker_edgecolor": color,
                "marker_every": None,
                "fill_alpha": 0.0,
                "is_conditional": True,  # 条件付きプロットのフラグ
                "group_values": gv,
            }
            plot_defs.append(plot_def)

        return plot_defs
