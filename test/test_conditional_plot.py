"""
ConditionalDataManager のユニットテスト。
data.csv のようなデータ構造と汎用的なデータの両方が
正しく処理されることを確認する。
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import io

from graphite.core.conditional_data_manager import ConditionalDataManager


def test_data_csv():
    """data.csv 形式: 複数条件列 + 複数結果列のテスト。"""
    csv_data = """Focal Length,Set %,Pressure (MPa),Mode,Absorption Rate (%),length mm,width mm
f75,25%,1.2,single,16.23,2.54,0.56
f75,25%,1,single,12.78,2.14,0.69
f75,25%,0.8,single,8.11,1.25,0.56
f75,100%,1.2,multi,49.94,8.35,2.9
f75,100%,1,multi,56.49,8.91,1.81
f75,100%,0.8,multi,36.95,7.09,1.85
f100,25%,1.2,single,32.39,4.02,1.06
f100,100%,1.2,multi,59.27,8.08,1.81
f100,100%,1,multi,56.13,8.02,2.1
f100,100%,0.8,multi,30.17,5.87,1.88
f150,100%,1.2,multi,34.5,5,1.17
f150,100%,1,multi,28.99,5.1,1.17
f150,100%,0.8,multi,11.74,3.9,1.2
"""
    dm = ConditionalDataManager()
    df = pd.read_csv(io.StringIO(csv_data))
    dm.set_dataframe(df)

    # 列分類テスト
    summary = dm.get_data_summary()
    print("=== data.csv 形式テスト ===")
    print(f"  全列: {summary['columns']}")
    print(f"  数値列: {summary['numeric_columns']}")
    print(f"  カテゴリカル列: {summary['categorical_columns']}")

    assert "Absorption Rate (%)" in summary["numeric_columns"]
    assert "length mm" in summary["numeric_columns"]
    assert "width mm" in summary["numeric_columns"]
    assert "Focal Length" in summary["categorical_columns"]
    assert "Mode" in summary["categorical_columns"]
    print("  ✓ 列分類: OK")

    # X軸マッピング推測テスト
    mapping = dm.suggest_x_mapping("Focal Length")
    print(f"  マッピング推測: {mapping}")
    assert mapping is not None
    assert mapping["f75"] == 75
    assert mapping["f100"] == 100
    assert mapping["f150"] == 150
    print("  ✓ マッピング推測: OK")

    # 数値列にはマッピング不要
    assert dm.suggest_x_mapping("Absorption Rate (%)") is None
    print("  ✓ 数値列マッピング不要: OK")

    # グループ化テスト: Pressure + Mode でグループ化
    series = dm.generate_series(
        x_column="Focal Length",
        y_column="length mm",
        group_columns=["Pressure (MPa)", "Mode"],
        x_mapping=mapping,
    )
    print(f"\n  系列数: {len(series)}")
    for s in series:
        print(f"    {s['label']}: x={s['x']}, y={s['y']}")

    assert len(series) > 0
    # 0.8 MPa single は f75 のデータが1つだけ
    s_08_single = [s for s in series
                    if s["group_values"].get("Pressure (MPa)") == 0.8
                    and s["group_values"].get("Mode") == "single"]
    assert len(s_08_single) == 1
    assert len(s_08_single[0]["x"]) == 1
    print("  ✓ グループ化: OK")

    # プロット定義生成テスト
    plot_defs = dm.generate_plot_definitions(
        x_column="Focal Length",
        y_column="length mm",
        group_columns=["Pressure (MPa)", "Mode"],
        x_mapping=mapping,
        color_column="Pressure (MPa)",
        marker_column="Mode",
        marker_fill_map={"single": "none", "multi": "full"},
    )
    print(f"\n  プロット定義数: {len(plot_defs)}")
    for pd_item in plot_defs:
        mfc = pd_item["marker_facecolor"]
        fill = "●" if mfc != "none" else "○"
        print(f"    {fill} {pd_item['label']}: "
              f"color={pd_item['color']}, marker={pd_item['marker']}")

    # single はマーカー白抜き
    for pd_item in plot_defs:
        if pd_item["group_values"].get("Mode") == "single":
            assert pd_item["marker_facecolor"] == "none", \
                f"single should be unfilled: {pd_item}"
        elif pd_item["group_values"].get("Mode") == "multi":
            assert pd_item["marker_facecolor"] != "none", \
                f"multi should be filled: {pd_item}"
    print("  ✓ マーカー塗りつぶし制御: OK")
    print("  ✓ data.csv 形式テスト完了\n")


def test_generic_numeric_data():
    """純粋な数値テーブル: 温度, 触媒, 反応時間, 収率。"""
    csv_data = """Temperature,Catalyst,Reaction_Time,Yield,Selectivity
100,A,30,45.2,89.1
100,A,60,67.8,85.3
100,B,30,52.1,91.2
100,B,60,71.3,88.7
150,A,30,58.9,82.4
150,A,60,79.2,78.9
150,B,30,63.5,86.1
150,B,60,85.7,81.3
200,A,30,72.1,75.2
200,A,60,88.4,70.1
200,B,30,75.8,79.8
200,B,60,92.1,73.5
"""
    dm = ConditionalDataManager()
    df = pd.read_csv(io.StringIO(csv_data))
    dm.set_dataframe(df)

    print("=== 汎用数値データテスト ===")
    summary = dm.get_data_summary()
    print(f"  数値列: {summary['numeric_columns']}")
    print(f"  カテゴリカル列: {summary['categorical_columns']}")

    # Catalyst は文字列なのでカテゴリカルに分類される
    assert "Catalyst" in summary["categorical_columns"]
    # Temperature, Reaction_Time は数値
    assert "Temperature" in summary["numeric_columns"]
    assert "Reaction_Time" in summary["numeric_columns"]
    print("  ✓ 列分類: OK")

    # グループ化
    series = dm.generate_series(
        x_column="Temperature",
        y_column="Yield",
        group_columns=["Catalyst", "Reaction_Time"],
    )
    print(f"  系列数: {len(series)}")
    for s in series:
        print(f"    {s['label']}: x={s['x']}, y={s['y']}")

    assert len(series) == 4  # A×30, A×60, B×30, B×60
    print("  ✓ 汎用数値データテスト完了\n")


def test_no_grouping():
    """グループ化なし: 単純なXYプロット。"""
    csv_data = """x,y
1,10
2,20
3,30
4,40
5,50
"""
    dm = ConditionalDataManager()
    df = pd.read_csv(io.StringIO(csv_data))
    dm.set_dataframe(df)

    print("=== グループ化なしテスト ===")
    series = dm.generate_series(
        x_column="x",
        y_column="y",
        group_columns=[],
    )
    assert len(series) == 1
    assert series[0]["x"] == [1, 2, 3, 4, 5]
    assert series[0]["y"] == [10, 20, 30, 40, 50]
    print("  ✓ グループ化なし: OK\n")


def test_mixed_data():
    """混合データ: 材料名 (カテゴリカル) をX軸にするテスト。"""
    csv_data = """Material,Treatment,Strength,Hardness
Steel,Heat,500,60
Steel,Cold,450,55
Aluminum,Heat,300,40
Aluminum,Cold,280,38
Titanium,Heat,800,70
Titanium,Cold,750,65
"""
    dm = ConditionalDataManager()
    df = pd.read_csv(io.StringIO(csv_data))
    dm.set_dataframe(df)

    print("=== 混合データテスト ===")
    summary = dm.get_data_summary()
    print(f"  カテゴリカル列: {summary['categorical_columns']}")

    # グループ化: Treatment で系列分け
    series = dm.generate_series(
        x_column="Material",
        y_column="Strength",
        group_columns=["Treatment"],
    )
    assert len(series) == 2  # Heat, Cold
    print(f"  系列数: {len(series)}")
    for s in series:
        print(f"    {s['label']}: x={s['x']}, y={s['y']}")
    print("  ✓ 混合データテスト完了\n")


def test_single_group_column():
    """グループ化列が1つのテスト。"""
    csv_data = """x,category,value
1,A,10
2,A,20
3,A,30
1,B,15
2,B,25
3,B,35
"""
    dm = ConditionalDataManager()
    df = pd.read_csv(io.StringIO(csv_data))
    dm.set_dataframe(df)

    print("=== 単一グループテスト ===")
    series = dm.generate_series(
        x_column="x",
        y_column="value",
        group_columns=["category"],
    )
    assert len(series) == 2
    s_a = [s for s in series if s["group_values"]["category"] == "A"][0]
    s_b = [s for s in series if s["group_values"]["category"] == "B"][0]
    assert s_a["x"] == [1, 2, 3]
    assert s_b["y"] == [15, 25, 35]
    print("  ✓ 単一グループテスト完了\n")


if __name__ == "__main__":
    test_data_csv()
    test_generic_numeric_data()
    test_no_grouping()
    test_mixed_data()
    test_single_group_column()
    print("=============================")
    print("全テスト完了!")
