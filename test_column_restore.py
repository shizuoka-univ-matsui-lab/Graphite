# -*- coding: utf-8 -*-
import json
import sys
import os
from pathlib import Path
import tkinter as tk
from graphite.app import GraphiteApp

root_dir = Path(__file__).parent
test_csv = str(root_dir / 'test' / 'data.csv')
if not Path(test_csv).exists():
    print(f'Test CSV not found: {test_csv}')
    sys.exit(1)

save_project_path = root_dir / 'test_column_restore.graphite'

try:
    r = tk.Tk()
    r.withdraw()
    app = GraphiteApp(r)

    # Load CSV
    print('Loading CSV...')
    app.data_manager.load_csv(test_csv)
    filenames = app.data_manager.get_all_filenames()
    print(f'Loaded files: {filenames}')

    if filenames:
        fname = filenames[0]
        cols = app.data_manager.get_columns(fname)
        print(f'Columns in {fname}: {cols}')

        # Choose specific columns (not the first ones)
        if len(cols) >= 3:
            x_col = cols[1]  # Pick 2nd column
            y_col = cols[2]  # Pick 3rd column
        elif len(cols) >= 2:
            x_col = cols[0]
            y_col = cols[1]
        else:
            x_col = cols[0] if cols else ''
            y_col = cols[0] if cols else ''

        print(f'Setting columns: x_col={x_col}, y_col={y_col}')

        # Save config with specific columns
        app.config_manager.current_config['plot']['x_file'] = fname
        app.config_manager.current_config['plot']['y_file'] = fname
        app.config_manager.current_config['plot']['x_col'] = x_col
        app.config_manager.current_config['plot']['y_col'] = y_col

        project = {
            "config": app.config_manager.get_config(),
            "files": list(app.data_manager.paths.values())
        }
        with open(save_project_path, 'w', encoding='utf-8') as f:
            json.dump(project, f, ensure_ascii=False, indent=2)

        print(
            f'Saved project. plot config: x_col={project["config"]["plot"]["x_col"]}, y_col={project["config"]["plot"]["y_col"]}')

        # Clear state
        print('\nClearing app state...')
        app.data_manager.datasets.clear()
        app.data_manager.paths.clear()
        app.config_manager.current_config = app.config_manager.default_config.copy()

        # Load project
        print('Loading project...')
        app.load_project(str(save_project_path))

        # Check restored columns
        panel = app.main_window.editor_panel
        restored_x_col = panel.x_col_combo.get()
        restored_y_col = panel.y_col_combo.get()

        print(f'\nRestored columns:')
        print(f'  X Col: {restored_x_col} (expected: {x_col})')
        print(f'  Y Col: {restored_y_col} (expected: {y_col})')

        cfg = app.config_manager.get_config('plot')
        print(f'\nConfig stored:')
        print(f'  x_col: {cfg.get("x_col")}')
        print(f'  y_col: {cfg.get("y_col")}')

        if restored_x_col == x_col and restored_y_col == y_col:
            print('\n? SUCCESS: Columns restored correctly!')
        else:
            print('\n? FAIL: Columns not restored correctly')
            sys.exit(1)

finally:
    try:
        r.destroy()
    except Exception:
        pass
