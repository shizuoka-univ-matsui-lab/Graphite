# -*- coding: utf-8 -*-
"""GUI automation script (ASCII-only docstring)
Loads a project, fills missing y_col values, refreshes plots and saves an image.
Exceptions and a simple log are written to gui_automation.log.
Run: python test_gui_automation.py
"""
from graphite.core.data_manager import DataManager
from graphite import GraphiteApp
import tkinter as tk
import sys
import os
import json
import traceback
import time

# add project path
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, proj_root)


LOG = []


def log(msg):
    ts = time.strftime('%Y-%m-%d %H:%M:%S')
    s = f"[{ts}] {msg}"
    print(s)
    LOG.append(s)


def find_project_file():
    for root, dirs, files in os.walk(os.path.join(os.path.dirname(__file__), '')):
        for fn in files:
            if fn == 'multi_plot1.graphite':
                return os.path.join(root, fn)
    return None


def main():
    try:
        proj_path = find_project_file()
        if not proj_path:
            raise FileNotFoundError('multi_plot1.graphite not found')
        log(f'Using project: {proj_path}')

        # start minimal Tk
        root = tk.Tk()
        # keep window hidden to allow automation
        root.withdraw()

        app = GraphiteApp(root)

        # load project through app (this will merge config and try to load files)
        app.load_project(path=proj_path)
        log('Project loaded into app')

        cfg = app.config_manager.get_config()
        plots = cfg.get('plots', [])
        log(f'Initial plots count: {len(plots)}')
        for i, p in enumerate(plots):
            log(f'Plot {i}: x_file={p.get("x_file")}, y_file={p.get("y_file")}, x_col={p.get("x_col")}, y_col={p.get("y_col")}')

        # Ensure each plot has at least one y_col for visible plotting
        changed = False
        for i, p in enumerate(plots):
            ycol = p.get('y_col')
            if not ycol:
                # try to infer from data manager
                yfile = p.get('y_file') or p.get('x_file')
                cols = app.data_manager.get_columns(yfile)
                if cols:
                    app.config_manager.update_plot(i, 'y_col', [cols[0]])
                    log(f'Filled missing y_col for plot {i} with {cols[0]}')
                    changed = True

        if changed:
            app.main_window.editor_panel._refresh_plots_ui()

        # refresh/render
        app.refresh_all()
        log('Called refresh_all()')

        # save figure
        out = os.path.join(os.path.dirname(__file__),
                           'gui_automation_output.png')
        try:
            app.main_window.canvas_handler.fig.savefig(out)
            log(f'Saved image to {out}')
        except Exception as e:
            log(f'Failed to save image: {e}')
            LOG.append(traceback.format_exc())

        # perform a UI action: add a new plot programmatically
        idx = app.config_manager.add_plot(
            x_file='', y_file='', x_col='', y_col=[], label='auto')
        app.main_window.editor_panel._refresh_plots_ui()
        log(f'Added new empty plot at index {idx}')

        # update new plot to use same files as first plot (if exists)
        if plots:
            first = plots[0]
            app.config_manager.update_plot(idx, 'x_file', first.get('x_file'))
            app.config_manager.update_plot(idx, 'y_file', first.get('y_file'))
            # pick same x_col and first y_col
            app.config_manager.update_plot(idx, 'x_col', first.get('x_col'))
            y0 = first.get('y_col')
            if isinstance(y0, list) and y0:
                app.config_manager.update_plot(idx, 'y_col', [y0[0]])
            elif isinstance(y0, str) and y0:
                app.config_manager.update_plot(idx, 'y_col', [y0])
            app.main_window.editor_panel._refresh_plots_ui()
            app.refresh_all()
            log('Added new plot and synchronized columns with first plot')

        # clean shutdown
        try:
            root.update()
        except Exception:
            pass
        root.destroy()

    except Exception as e:
        LOG.append(traceback.format_exc())
        print('ERROR during automation:', e)
        raise
    finally:
        # write log
        try:
            with open(os.path.join(os.path.dirname(__file__), 'gui_automation.log'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(LOG))
        except Exception:
            pass


if __name__ == '__main__':
    main()
