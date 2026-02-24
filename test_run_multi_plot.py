# -*- coding: utf-8 -*-
import json
import tkinter as tk
import os
from graphite.core.data_manager import DataManager
from graphite.core.config_manager import ConfigManager
from graphite.plot.canvas_handler import CanvasHandler

# find multi_plot1.graphite under the test directory (avoid non-ascii literals)
proj_path = None
for root, dirs, files in os.walk(os.path.join(os.path.dirname(__file__), '')):
    for fn in files:
        if fn == 'multi_plot1.graphite':
            proj_path = os.path.join(root, fn)
            break
    if proj_path:
        break

if not proj_path:
    raise FileNotFoundError('multi_plot1.graphite not found under test folder')

print('Using project:', proj_path)
with open(proj_path, 'r', encoding='utf-8') as f:
    proj = json.load(f)

cm = ConfigManager()
cm.merge_from_project(proj)
config = cm.get_config()

# Load files
dm = DataManager()
files = proj.get('files', [])
for p in files:
    if os.path.exists(p):
        print('Loading', p)
        dm.load_csv(p)
    else:
        print('Missing file:', p)

# Create hidden Tk root to host CanvasHandler
root = tk.Tk()
root.withdraw()
frame = tk.Frame(root)
frame.pack()
ch = CanvasHandler(frame)
# attach controller minimal stub if needed
ch.controller = None

# Attempt to render
try:
    ch.update_plot(dm, config)
    out = os.path.join(os.path.dirname(__file__), 'multi_plot_test.png')
    ch.fig.savefig(out)
    print('Saved rendered image to', out)
    success = True
except Exception as e:
    print('Render error:', e)
    success = False
finally:
    root.destroy()

# Report whether multiple plots present
plots = config.get('plots', [])
print('Number of plots in config:', len(plots))
for i, p in enumerate(plots):
    print(i, p.get('x_file'), p.get('y_file'), p.get('x_col'), p.get('y_col'))

if success and len(plots) > 1:
    print('MULTI_PLOT_OK')
else:
    print('MULTI_PLOT_FAILED')
