r"""画控制框图：串级 PD（上）与 LQR（下）。

用法：
    python blockdiagram.py -o ..\docs\figs\block_diagram.png

输出是一张两面板的 PNG，可直接插进文档。不依赖 Webots，也不依赖 numpy。
"""

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle

CANDIDATES = ["Microsoft YaHei", "SimHei", "DengXian", "SimSun", "Noto Sans CJK SC"]

BOX_FC, BOX_EC = "#e8f0fe", "#1a3d7c"
SUM_FC, SUM_EC = "#ffffff", "#1a3d7c"
LINE = "#1a3d7c"
SIG = "#b3261e"
NOTE = "#5b6b8c"


def pick_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in CANDIDATES:
        if name in have:
            return name
    return None


def box(ax, x, y, w, h, text, fs=13, sub=None):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                       boxstyle="round,pad=0.04,rounding_size=0.08",
                       fc=BOX_FC, ec=BOX_EC, lw=1.6, zorder=3)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, zorder=4)
    if sub:
        ax.text(x, y - h / 2 - 0.16, sub, ha="center", va="top",
                fontsize=10, color=NOTE, zorder=4)


def summing(ax, x, y, signs, r=0.20):
    """signs: dict，键为 'left'/'right'/'up'/'down'，值为 '+' 或 '-'。"""
    ax.add_patch(Circle((x, y), r, fc=SUM_FC, ec=SUM_EC, lw=1.6, zorder=3))
    off = r * 0.60
    pos = {"left": (x - off, y), "right": (x + off, y),
           "down": (x, y - off), "up": (x, y + off)}
    for side, s in signs.items():
        ax.text(pos[side][0], pos[side][1], s, ha="center", va="center",
                fontsize=12, zorder=5)


def arrow(ax, p0, p1, color=LINE, lw=1.5, ms=11):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=ms,
                                 color=color, lw=lw, shrinkA=0, shrinkB=0, zorder=2))


def polyline(ax, pts, color=LINE, lw=1.5):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, zorder=2, solid_capstyle="round")


def panel_pd(ax):
    ax.set_xlim(-0.2, 11.9)
    ax.set_ylim(1.05, 6.15)
    ax.axis("off")
    ax.set_title("(a) 串级 PD：外环决定“杆该倒多少”，内环决定“用多大力”",
                 fontsize=14, pad=4)

    y = 4.35
    r = 0.20
    ax.text(0.05, y, r"$x_{ref}$", fontsize=14, va="center")
    arrow(ax, (0.45, y), (1.28, y))
    summing(ax, 1.50, y, {"left": "+", "down": "-"})
    arrow(ax, (1.70, y), (2.32, y))
    box(ax, 2.60, y, 0.56, 0.50, r"$K_X$")
    arrow(ax, (2.88, y), (3.78, y))
    summing(ax, 4.00, y, {"left": "+", "down": "+"})
    ax.text(4.66, y + 0.24, r"$\theta_{ref}$", fontsize=13, ha="center")
    arrow(ax, (4.20, y), (5.08, y))
    summing(ax, 5.30, y, {"left": "+", "down": "-"})
    arrow(ax, (5.50, y), (6.14, y))
    box(ax, 6.45, y, 0.62, 0.50, r"$K_\theta$")
    arrow(ax, (6.76, y), (7.58, y))
    summing(ax, 7.80, y, {"left": "+", "down": "-"})
    ax.text(8.24, y + 0.24, r"$F$", fontsize=13, ha="center")
    arrow(ax, (8.00, y), (8.72, y))
    box(ax, 9.40, y, 1.34, 0.86, "小车 + 摆杆\n（物理世界）", fs=12)
    arrow(ax, (10.07, y), (10.55, y))
    ax.text(10.74, y, r"$x$", fontsize=14, va="center", color=SIG)

    # 环路标注
    ax.text(2.60, 5.05, "外环：位置 → 目标倾角", fontsize=11, ha="center", color=NOTE)
    ax.text(6.45, 5.05, "内环：角度 → 推力", fontsize=11, ha="center", color=NOTE)

    # 右侧汇总母线
    trunk_x = 10.95
    polyline(ax, [(10.55, y), (trunk_x, y)])
    ax.plot([trunk_x], [y], marker="o", ms=4.5, color=LINE, zorder=3)
    polyline(ax, [(trunk_x, y), (trunk_x, 1.70)])

    # 1) 位置反馈 x -> S1
    polyline(ax, [(trunk_x, 1.70), (1.50, 1.70), (1.50, y - r)])
    arrow(ax, (1.50, 1.70), (1.50, y - r))
    ax.text(6.10, 1.44, r"位置反馈 $x$（传感器 $cart\_pos$）", fontsize=11,
            ha="center", color=SIG)

    # 2) 速度阻尼 ẋ -> KDX -> S2
    polyline(ax, [(trunk_x, 2.32), (5.42, 2.32)])
    box(ax, 5.06, 2.32, 0.68, 0.46, r"$K_{DX}$", fs=12,
        sub=r"速度阻尼 $\dot x$")
    arrow(ax, (4.72, 2.32), (4.00, 2.32))
    arrow(ax, (4.00, 2.32), (4.00, y - r))

    # 3) 角度反馈 θ -> S3
    polyline(ax, [(trunk_x, 3.12), (5.30, 3.12), (5.30, y - r)])
    arrow(ax, (5.30, 3.12), (5.30, y - r))
    ax.text(7.95, 2.86, r"角度反馈 $\theta$（传感器 $pole\_angle$）",
            fontsize=11, ha="center", color=SIG)

    # 4) 角速度阻尼 θ̇ -> KDTH -> S4
    polyline(ax, [(trunk_x, 3.72), (8.74, 3.72)])
    box(ax, 8.36, 3.72, 0.72, 0.46, r"$K_{D\theta}$", fs=12,
        sub=r"角速度阻尼 $\dot\theta$")
    arrow(ax, (8.00, 3.72), (7.80, 3.72))
    arrow(ax, (7.80, 3.72), (7.80, y - r))

    ax.text(0.05, 5.75,
            r"$F = K_\theta\left[\,(\theta_{ref}-\theta) - K_{D\theta}\dot\theta\right]$,   "
            r"$\theta_{ref} = K_X(x_{ref}-x) + K_{DX}\dot x$",
            fontsize=12, va="center")


def panel_lqr(ax):
    ax.set_xlim(-0.2, 11.9)
    ax.set_ylim(0.15, 3.55)
    ax.axis("off")
    ax.set_title("(b) LQR：四个状态乘一个增益矩阵，一次算完",
                 fontsize=14, pad=4)

    y = 2.10
    r = 0.20
    ax.text(0.05, y, r"$x_{ref}$", fontsize=14, va="center")
    arrow(ax, (0.45, y), (1.28, y))
    summing(ax, 1.50, y, {"left": "+", "down": "-"})
    arrow(ax, (1.70, y), (2.62, y))
    box(ax, 3.68, y, 1.56, 0.84, r"$K = R^{-1}B^{\top}P$" + "\n（4×4 增益）", fs=12)
    arrow(ax, (4.46, y), (5.42, y))
    ax.text(5.72, y + 0.22, r"$F$", fontsize=13, ha="center")
    arrow(ax, (5.58, y), (6.62, y))
    box(ax, 7.30, y, 1.32, 0.84, "小车 + 摆杆\n（物理世界）", fs=12)
    arrow(ax, (7.96, y), (8.76, y))
    ax.text(8.94, y, r"$x$", fontsize=14, va="center", color=SIG)

    polyline(ax, [(8.76, y), (9.40, y), (9.40, 0.72), (1.50, 0.72), (1.50, y - r)])
    arrow(ax, (1.50, 0.72), (1.50, y - r))
    ax.text(5.45, 0.46,
            r"反馈向量 $[\,x,\ \dot x,\ \theta,\ \dot\theta\,]^{\top}$"
            r"（四个状态一起进矩阵）",
            fontsize=11, ha="center", color=SIG)
    ax.text(3.68, 1.18,
            r"$F = -K\,[\,x-x_{ref},\ \dot x,\ \theta,\ \dot\theta\,]^{\top}$",
            fontsize=12, ha="center")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="block_diagram.png")
    ap.add_argument("--dpi", type=int, default=170)
    args = ap.parse_args()

    font = pick_font()
    if font:
        plt.rcParams["font.family"] = font
    plt.rcParams["axes.unicode_minus"] = False

    fig = plt.figure(figsize=(11.0, 8.8))
    ax1 = fig.add_axes([0.02, 0.50, 0.96, 0.48])
    ax2 = fig.add_axes([0.02, 0.04, 0.96, 0.40])
    panel_pd(ax1)
    panel_lqr(ax2)

    out = os.path.abspath(args.out)
    fig.savefig(out, dpi=args.dpi, bbox_inches="tight", facecolor="white")
    print("[fig]", out, "font=", font)


if __name__ == "__main__":
    main()
