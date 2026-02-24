# -*- coding: utf-8 -*-
import sys
import traceback
from pathlib import Path
import tkinter as tk
from graphite.app import GraphiteApp

root = Path(__file__).parent
pp = None
for fp in (root / 'test').rglob('tek0000CH2.graphite'):
    pp = str(fp)
    break
if pp is None:
    print('project file not found')
    sys.exit(1)

print('Found project:', pp)
try:
    r = tk.Tk()
    r.withdraw()
    app = GraphiteApp(r)
    print('GraphiteApp created')
    try:
        print('Calling load_project...')
        app.load_project(pp)
        print('load_project returned without exception')
    except Exception:
        traceback.print_exc()
    finally:
        try:
            r.destroy()
        except Exception:
            pass
except Exception:
    traceback.print_exc()
