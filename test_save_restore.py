# -*- coding: utf-8 -*-
import json
import sys
import os
from pathlib import Path
import tkinter as tk
from graphite.app import GraphiteApp

root_dir = Path(__file__).parent

# Use existing test data.csv
test_csv = str(root_dir / 'test' / 'data.csv')
if not Path(test_csv).exists():
    print(f'Test CSV not found: {test_csv}')
    sys.exit(1)
print(f'Using test CSV: {test_csv}')

# Paths
save_project_path = root_dir / 'test_save_restore.graphite'
test_log = root_dir / 'test_save_restore.log'

try:
    r = tk.Tk()
    r.withdraw()
    app = GraphiteApp(r)

    # Load CSV
    print('Loading CSV...')
    app.data_manager.load_csv(test_csv)
    filenames = app.data_manager.get_all_filenames()
    print(f'Loaded files: {filenames}')

    # Set up some config
    app.config_manager.current_config['title']['text'] = 'Test Project Title'
    app.config_manager.current_config['title']['x'] = 45
    app.config_manager.current_config['title']['y'] = 92
    app.config_manager.current_config['legend']['show'] = True
    app.config_manager.current_config['legend']['x'] = 70
    app.config_manager.current_config['legend']['y'] = 20

    if filenames:
        app.config_manager.current_config['plot']['x_file'] = filenames[0]
        app.config_manager.current_config['plot']['y_file'] = filenames[0]
        cols = app.data_manager.get_columns(filenames[0])
        if len(cols) >= 2:
            app.config_manager.current_config['plot']['x_col'] = cols[0]
            app.config_manager.current_config['plot']['y_col'] = cols[1]

    # Save project (directly, bypassing dialog)
    print('Saving project...')
    project = {
        "config": app.config_manager.get_config(),
        "files": list(app.data_manager.paths.values())
    }
    with open(save_project_path, 'w', encoding='utf-8') as f:
        json.dump(project, f, ensure_ascii=False, indent=2)

    # Read saved JSON
    with open(save_project_path) as f:
        saved_data = json.load(f)
    print(f'Saved config keys: {list(saved_data.get("config", {}).keys())}')
    print(f'Saved files: {saved_data.get("files", [])}')

    # Clear and reload
    print('\nResetting app state...')
    app.data_manager.datasets.clear()
    app.data_manager.paths.clear()
    app.config_manager.current_config = app.config_manager.default_config.copy()

    print('Loading project...')
    app.load_project(str(save_project_path))

    # Check restored state
    print('\nRestored state:')
    cfg = app.config_manager.get_config()
    print(f'Title: {cfg.get("title", {})}')
    print(f'Legend: {cfg.get("legend", {})}')
    print(f'Plot config: {cfg.get("plot", {})}')
    print(f'Loaded filenames: {app.data_manager.get_all_filenames()}')

    # Log results
    with open(test_log, 'w', encoding='utf-8') as f:
        f.write('=== SAVE/RESTORE TEST ===\n\n')
        f.write('SAVED CONFIG:\n')
        f.write(json.dumps(saved_data.get('config', {}),
                indent=2, ensure_ascii=False))
        f.write('\n\nRESTORED CONFIG:\n')
        f.write(json.dumps(cfg, indent=2, ensure_ascii=False))
        f.write(
            f'\n\nRESTORED FILENAMES: {app.data_manager.get_all_filenames()}')

    print(f'\nTest log saved to {test_log}')

finally:
    try:
        r.destroy()
    except Exception:
        pass
