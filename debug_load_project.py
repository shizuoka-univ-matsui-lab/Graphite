# -*- coding: utf-8 -*-
import traceback
import json
import sys
from graphite.app import GraphiteApp
import tkinter as tk
from pathlib import Path
# locate the test file by name under test/ directory to avoid non-ASCII literal
root = Path(__file__).parent
test_dir = root / 'test'
p = None
for fp in test_dir.rglob('tek0000CH2.graphite'):
    p = str(fp)
    break
if p is None:
    raise FileNotFoundError('tek0000CH2.graphite not found under test/')
try:
    root = tk.Tk()
    root.withdraw()
    app = GraphiteApp(root)
    with open(p, 'r', encoding='utf-8') as f:
        proj = json.load(f)
    try:
        app.config_manager.merge_from_project(proj)
        files = proj.get('files', [])
        for fp in files:
            print('Loading file', fp)
            app.data_manager.load_csv(fp)
        print('Update UI...')
        app._update_data_ui(app.data_manager.get_all_filenames())
    except Exception as e:
        traceback.print_exc()
        print('Exception during project merge/load:', e)
except Exception:
    traceback.print_exc()
    sys.exit(1)
finally:
    try:
        root.destroy()
    except Exception:
        pass
