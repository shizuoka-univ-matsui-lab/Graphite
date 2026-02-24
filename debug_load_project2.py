# -*- coding: utf-8 -*-
import traceback
import json
import sys
from graphite.app import GraphiteApp
import tkinter as tk
from pathlib import Path
root = Path(__file__).parent
test_dir = root / 'test'
pp = None
for fp in test_dir.rglob('tek0000CH2.graphite'):
    pp = str(fp)
    break
if pp is None:
    raise FileNotFoundError('tek0000CH2.graphite not found under test/')
try:
    r = tk.Tk()
    r.withdraw()
    app = GraphiteApp(r)
    try:
        app.load_project(pp)
    except Exception as e:
        traceback.print_exc()
        print('Exception in app.load_project:', e)
except Exception:
    traceback.print_exc()
finally:
    try:
        r.destroy()
    except Exception:
        pass
