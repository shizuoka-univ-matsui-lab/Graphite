# Graphite - 複数データシリーズ対応ガイド

## 概要

Graphiteが複数データシリーズのプロットに対応しました。plot.ipynbで実装されていた複雑なグループ化・色分け機能がGraphiteで利用できるようになりました。

## 主な機能

### 1. スタイルファイル（JSON形式）

設定を別ファイルで管理できるようになりました：

- `assets/template/default_style.json` - デフォルトスタイル
- `assets/template/plot_style.json` - plot.ipynbのようなスタイル設定例

### 2. 複数シリーズプロット

設定で以下のパラメータを指定すると、自動的にグループ化・色分け・マーカー変更されます：

```json
{
  "plot": {
    "x_col": "F-number",
    "y_col": "Absorption Rate (%)",
    "group_by": ["Pressure (MPa)", "Mode"],
    "color_by": "Pressure (MPa)",
    "marker_by": "Mode",
    "colormap": "viridis",
    "markers": ["o", "s", "^", "D"],
    "linewidth": 3,
    "markersize": 15,
    "markeredgewidth": 2,
    "mark_face": {
      "single": "none",
      "multi": "auto"
    }
  }
}
```

## 使用方法

### オプション 1: GUIで使用

1. CSVファイルを読み込む
2. エディタパネルの「Element」で「plot」を選択
3. プロット設定を入力：
   - `x_col`: X軸のカラム名
   - `y_col`: Y軸のカラム名
   - `group_by`: グループ化キー（カンマ区切り）
   - `color_by`: 色分けするキー
   - `marker_by`: マーカーを変更するキー

### オプション 2: プロジェクトファイルで指定

`.graphite` ファイル（JSON形式）で以下のように指定します：

```json
{
  "plot": {
    "x_file": "data.csv",
    "y_file": "data.csv",
    "x_col": "F-number",
    "y_col": "Absorption Rate (%)",
    "group_by": ["Pressure (MPa)", "Mode"],
    "color_by": "Pressure (MPa)",
    "marker_by": "Mode",
    "colormap": "viridis",
    "markers": ["o", "s", "^", "D"]
  },
  "title": {
    "text": "Absorption vs F-number",
    "x": 50,
    "y": 95,
    "size": 40
  },
  "xlabel": {
    "text": "F-number, -",
    "x": 50,
    "y": 8,
    "size": 45
  },
  "ylabel": {
    "text": "Absorption Rate, %",
    "x": 8,
    "y": 50,
    "size": 45,
    "rotation": 90
  }
}
```

## 実装詳細

### StyleManager (graphite/core/style_manager.py)

- JSON形式のスタイルファイルを管理
- スタイルのロード・保存・マージ機能を提供

### Canvas Handler 拡張

- `_plot_single_series()`: 従来の単一シリーズプロット
- `_plot_multi_series()`: グループ化された複数シリーズプロット
- `_apply_style_settings()`: スタイル設定を適用

### 設定の優先順位

1. プロジェクトファイル（.graphite）の設定が最優先
2. スタイルテンプレートの設定を継承
3. デフォルトスタイル（default_style.json）

## サンプルデータセット

`test/plot.ipynb` のようなデータをCSVで準備：

```csv
Focal Length,Pressure (MPa),Mode,Absorption Rate (%)
f75,10,single,30
f100,10,single,45
f150,10,single,60
f75,20,multi,25
f100,20,multi,40
f150,20,multi,55
```

このとき、F値を自動計算する場合は、別途カラムを追加するか、プロジェクトで変換式を指定してください。

## トラブルシューティング

### グラフが複数シリーズで表示されない場合

- `group_by` が設定されているか確認
- カラム名が正確か確認
- `color_by` と `marker_by` のキーがデータの値と一致しているか確認

### スタイルが反映されない場合

- `default_style.json` または `plot_style.json` のJSONが有効か確認
- スタイルファイルのパスが正しいか確認

## 今後の拡張予定

- 複数ファイルの結合プロット
- カスタム計算カラムの自動生成
- インタラクティブなグループ選択UI
