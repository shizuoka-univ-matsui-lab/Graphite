"""条件付きプロット→PlotUIブリッジの統合テスト"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import io
from graphite.core.config_manager import ConfigManager
from graphite.core.conditional_data_manager import ConditionalDataManager

def test_bridge():
    csv_data = '''Focal Length,Pressure (MPa),Mode,Absorption Rate (%)
f75,0.8,multi,7.09
f100,0.8,multi,5.87
f150,0.8,multi,3.90
f75,1.0,multi,8.91
f100,1.0,multi,8.02
'''
    cdm = ConditionalDataManager()
    cdm.df = pd.read_csv(io.StringIO(csv_data))
    cdm._classify_columns()

    plot_defs = cdm.generate_plot_definitions(
        x_column='Focal Length',
        y_column='Absorption Rate (%)',
        group_columns=['Pressure (MPa)'],
        x_mapping=cdm.suggest_x_mapping('Focal Length')
    )
    print(f"Generated {len(plot_defs)} plot definitions")
    assert len(plot_defs) == 2

    # Register to config_manager (simulating _apply_plot)
    cm = ConfigManager()
    for pd_item in plot_defs:
        idx = cm.add_plot()
        plot = cm.get_plot(idx)
        plot['is_conditional'] = True
        plot['x_data'] = pd_item.get('x_data', [])
        plot['y_data'] = pd_item.get('y_data', [])
        plot['label'] = pd_item.get('label', '')
        plot['color'] = pd_item.get('color', '#1f77b4')
        plot['marker'] = pd_item.get('marker', 'o')
        plot['marker_facecolor'] = pd_item.get('marker_facecolor', 'auto')
        plot['width'] = pd_item.get('width', 1.5)
        plot['is_locked'] = True
        plot['group_values'] = pd_item.get('group_values', {})

    plots = cm.get_plots()
    assert len(plots) == 2, f"Expected 2 plots, got {len(plots)}"
    for i, p in enumerate(plots):
        assert p['is_conditional'] == True
        assert len(p['x_data']) > 0
        assert len(p['y_data']) > 0
        print(f"  [{i}] {p['label']}: color={p['color']}, marker={p['marker']}, groups={p['group_values']}")
    print("[PASS] Plots stored correctly")

    # Style editing preserves data
    cm.update_plot(0, 'color', '#FF0000')
    cm.update_plot(0, 'marker', 's')
    cm.update_plot(0, 'width', 3.0)
    p0 = cm.get_plot(0)
    assert p0['color'] == '#FF0000'
    assert p0['marker'] == 's'
    assert p0['width'] == 3.0
    assert p0['is_conditional'] == True
    assert len(p0['x_data']) > 0
    print("[PASS] Style editing preserves conditional data")

    # Remove conditional plots
    plots = cm.get_plots()
    for i in range(len(plots) - 1, -1, -1):
        if plots[i].get('is_conditional', False):
            cm.remove_plot(i)
    assert len(cm.get_plots()) == 0
    print("[PASS] Conditional plots removable")

    print("\n=== All bridge tests passed! ===")

if __name__ == '__main__':
    test_bridge()
