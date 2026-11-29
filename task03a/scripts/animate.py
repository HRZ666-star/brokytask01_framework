"""把 data/sim_*.csv 渲染成动画（不依赖 Webots 的 OpenGL）。

用法：
  python scripts/animate.py data/sim_pd.csv -o docs/figs/balance_pd.gif
"""

import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import numpy as np


def load(path):
    cols = {}
    with open(path, "r", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        for k in rd.fieldnames:
            cols[k] = []
        for row in rd:
            for k, v in row.items():
                cols[k].append(float(v))
    return cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--out", default="docs/figs/balance.gif")
    ap.add_argument("--stride", type=int, default=2, help="每隔多少行取一帧")
    args = ap.parse_args()

    d = load(args.csv)
    t, x, th = np.array(d["t"]), np.array(d["x"]), np.array(d["theta"])
    idx = range(0, len(t), args.stride)

    PIVOT_H = 0.06      # 转轴高出小车中心 [m]
    POLE_L = 0.5        # 杆长 [m]

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.set_xlim(-0.7, 0.9)
    ax.set_ylim(-0.35, 0.95)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)
    ax.set_xlabel("x [m]")
    ax.axhline(0.0, color="#888", lw=1.0)

    cart = Rectangle((0, 0), 0.2, 0.1, color="#2673d9", zorder=2)
    pole, = ax.plot([], [], color="#d63a2e", lw=5, solid_capstyle="round", zorder=3)
    pivot = Circle((0, 0), 0.012, color="#222", zorder=4)
    ax.add_patch(cart)
    ax.add_patch(pivot)
    title = ax.set_title("")

    def frame(i):
        cx, cth = x[i], th[i]
        cart.set_xy((cx - 0.1, 0.0))
        px, py = cx, 0.05 + PIVOT_H
        # theta > 0 -> 顶端朝 -X
        ex, ey = px - POLE_L * np.sin(cth), py + POLE_L * np.cos(cth)
        pole.set_data([px, ex], [py, ey])
        pivot.center = (px, py)
        title.set_text(f"t = {t[i]:.2f} s     x = {cx:+.3f} m     theta = {cth:+.3f} rad")

    from matplotlib.animation import FuncAnimation, PillowWriter
    anim = FuncAnimation(fig, frame, frames=list(idx), interval=20)
    out = args.out if os.path.isabs(args.out) else os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    anim.save(out, writer=PillowWriter(fps=50))
    print("[anim]", out, f"frames={len(list(idx))}")


if __name__ == "__main__":
    main()
