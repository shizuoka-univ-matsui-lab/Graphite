# -*- coding: utf-8 -*-
import json
import sys
import os
from pathlib import Path
import tkinter as tk
from graphite.app import GraphiteApp

root = Path(__file__).parent
pp = None
for fp in (root / 'test').rglob('tek0000CH2.graphite'):
    pp = str(fp)
    break

if pp is None:
    print('tek0000CH2.graphite not found')
    sys.exit(1)

print(f'Loading: {pp}')

try:
    r = tk.Tk()
    r.withdraw()
    app = GraphiteApp(r)

    # Load the problematic project
    app.load_project(pp)

    # Check what was restored
    panel = app.main_window.editor_panel
    plot_cfg = app.config_manager.get_config('plot')

    print('\nRestored state:')
    print(f'  X File: {panel.x_file_combo.get()}')
    print(f'  X Col: {panel.x_col_combo.get()}')
    print(f'  Y File: {panel.y_file_combo.get()}')
    print(f'  Y Col: {panel.y_col_combo.get()}')

    print(f'\nStored in config:')
    print(f'  x_file: {plot_cfg.get("x_file")}')
    print(f'  x_col: {plot_cfg.get("x_col")}')
    print(f'  y_file: {plot_cfg.get("y_file")}')
    print(f'  y_col: {plot_cfg.get("y_col")}')

    # Read raw project file to see what was saved
    with open(pp) as f:
        raw_proj = json.load(f)

    print(f'\nRaw project file plot config:')
    raw_plot = raw_proj.get('config', {}).get('plot', {})
    print(f'  x_col: {raw_plot.get("x_col")}')
    print(f'  y_col: {raw_plot.get("y_col")}')

finally:
    try:
        r.destroy()
    except Exception:
        pass
