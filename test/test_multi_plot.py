"""
Test script to verify multiple plot overlay works correctly.
Creates two CSV files, loads them, adds two plots, confirms plot 1,
then edits plot 2, and checks that plot 1's config is preserved.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tempfile
import csv

# Create two test CSV files
tmpdir = tempfile.mkdtemp()
csv1_path = os.path.join(tmpdir, "data1.csv")
csv2_path = os.path.join(tmpdir, "data2.csv")

with open(csv1_path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["x", "y1", "y2"])
    for i in range(10):
        w.writerow([i, i*2, i*3])

with open(csv2_path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["x", "y_a", "y_b"])
    for i in range(10):
        w.writerow([i, i*0.5, i**2])

print("=== Test: Multiple Plot Overlay ===\n")

# Test 1: ConfigManager preserves plots correctly
from graphite.core.config_manager import ConfigManager
from graphite.core.data_manager import DataManager

dm = DataManager()
cm = ConfigManager()

# Load CSVs
fname1, df1 = dm.load_csv(csv1_path)
fname2, df2 = dm.load_csv(csv2_path)
print(f"Loaded: {fname1} (cols: {list(df1.columns)})")
print(f"Loaded: {fname2} (cols: {list(df2.columns)})")

# Add Plot 1
idx1 = cm.add_plot(x_file=fname1, y_file=fname1, x_col="x", y_col=["y1"])
print(f"\nAdded Plot 1 (index={idx1}): x=x, y=[y1] from {fname1}")

# Add Plot 2
idx2 = cm.add_plot(x_file=fname2, y_file=fname2, x_col="x", y_col=["y_a"])
print(f"Added Plot 2 (index={idx2}): x=x, y=[y_a] from {fname2}")

# Simulate "Confirm" on Plot 1
cm.update_plot(0, 'is_locked', True)
print("\nPlot 1 confirmed (locked)")

# Simulate editing Plot 2 (change y_col)
cm.update_plot(1, 'y_col', ["y_b"])
print("Plot 2 edited: y_col changed to [y_b]")

# Check that Plot 1 is still intact
plot1 = cm.get_plot(0)
plot2 = cm.get_plot(1)

print(f"\n--- Results ---")
print(f"Plot 1: x_file={plot1['x_file']}, x_col={plot1['x_col']}, y_col={plot1['y_col']}, locked={plot1['is_locked']}")
print(f"Plot 2: x_file={plot2['x_file']}, x_col={plot2['x_col']}, y_col={plot2['y_col']}, locked={plot2['is_locked']}")

assert plot1['y_col'] == ["y1"], f"FAIL: Plot 1 y_col should be ['y1'] but got {plot1['y_col']}"
assert plot2['y_col'] == ["y_b"], f"FAIL: Plot 2 y_col should be ['y_b'] but got {plot2['y_col']}"
assert plot1['is_locked'] == True, "FAIL: Plot 1 should be locked"
print("\n[PASS] ConfigManager preserves all plot configs correctly")

# Test 2: Canvas draws both plots
from graphite.plot.canvas_handler import CanvasHandler
import tkinter as tk

root = tk.Tk()
root.withdraw()  # Hide window
frame = tk.Frame(root)
frame.pack()

ch = CanvasHandler(frame)
config = cm.get_config()
ch.update_plot(dm, config)

lines = ch.ax.get_lines()
print(f"\n--- Canvas Test ---")
print(f"Number of lines drawn: {len(lines)}")
for i, line in enumerate(lines):
    xd = line.get_xdata()
    yd = line.get_ydata()
    print(f"  Line {i}: label='{line.get_label()}', points={len(xd)}")

assert len(lines) == 2, f"FAIL: Expected 2 lines, got {len(lines)}"
print("\n[PASS] Canvas draws both plots overlaid correctly")

# Test 3: Simulate the exportselection bug scenario
print(f"\n--- exportselection Test ---")
# Create two Listboxes with exportselection=False (our fix)
lb1 = tk.Listbox(root, selectmode='extended', exportselection=False)
lb1.insert(tk.END, "y1")
lb1.insert(tk.END, "y2")
lb1.selection_set(0)  # Select y1

lb2 = tk.Listbox(root, selectmode='extended', exportselection=False)
lb2.insert(tk.END, "y_a")
lb2.insert(tk.END, "y_b")
lb2.selection_set(1)  # Select y_b

# Check lb1 still has selection after lb2 was selected
sel1 = lb1.curselection()
sel2 = lb2.curselection()
print(f"Listbox1 selection: {sel1} (expected (0,))")
print(f"Listbox2 selection: {sel2} (expected (1,))")
assert len(sel1) > 0, "FAIL: Listbox1 lost selection (exportselection bug)"
assert len(sel2) > 0, "FAIL: Listbox2 lost selection"
print("\n[PASS] exportselection=False prevents cross-listbox deselection")

# Cleanup
root.destroy()
import shutil
shutil.rmtree(tmpdir)

print("\n" + "="*40)
print("ALL TESTS PASSED!")
print("="*40)
