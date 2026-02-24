# graphite/__init__.py で GraphiteApp を公開しているため、こう書ける
from graphite import GraphiteApp
import tkinter as tk


def main():
    root = tk.Tk()
    # アプリのインスタンス化
    app = GraphiteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
