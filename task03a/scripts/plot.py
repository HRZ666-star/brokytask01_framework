"""读 data/sim_*.csv，算阶跃响应指标并画对比图。

用法：
  python scripts/plot.py data/sim_pd.csv data/sim_lqr.csv -o docs/figs/balance_compare.png
"""

import sys
import csv
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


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


def metrics(d, x_step, t_step):
    t, x, th, F = d["t"], d["x"], d["theta"], d["F"]
    idx = [i for i, ti in enumerate(t) if ti >= t_step]
    xs = [x[i] for i in idx]
    m = {}
    m["peak_F"] = max(abs(v) for v in F)
    m["peak_theta"] = max(abs(v) for v in th)
    m["x_final"] = xs[-1]
    m["ss_err"] = abs(xs[-1] - x_step)
    band = 0.02 * abs(x_step)
    over = max(xs) - x_step
    m["overshoot_pct"] = 100.0 * over / x_step if over > 0 else 0.0
    # 10% -> 90% 上升时间
    t10 = next((t[i] for i in idx if x[i] >= 0.1 * x_step), None)
    t90 = next((t[i] for i in idx if x[i] >= 0.9 * x_step), None)
    m["rise_s"] = (t90 - t10) if (t10 is not None and t90 is not None) else float("nan")
    # 调节时间：最后一次离开 ±2% 带
    settle = t_step
    for i in idx:
        if abs(x[i] - x_step) > band:
            settle = t[i]
    m["settle_s"] = settle - t_step
    tail = [abs(th[i]) for i in range(len(t)) if t[i] > settle]
    m["theta_after_settle"] = max(tail) if tail else abs(th[-1])
    if settle >= t[-1] - 1e-9:
        m["settle_s"] = float("nan")  # 窗口内从未进入 ±2% 带
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csvs", nargs="+")
    ap.add_argument("-o", "--out", default="docs/figs/balance_compare.png")
    ap.add_argument("--x-step", type=float, default=0.3)
    ap.add_argument("--t-step", type=float, default=1.0)
    ap.add_argument("--labels", default=None, help="逗号分隔的曲线名，按 csv 顺序")
    args = ap.parse_args()

    data = [(os.path.basename(p).replace("sim_", "").replace(".csv", "").upper(), load(p)) for p in args.csvs]
    if args.labels:
        names = [s.strip() for s in args.labels.split(",")]
        if len(names) != len(data):
            raise SystemExit(f"--labels 给了 {len(names)} 个，但 csv 有 {len(data)} 个")
        data = [(names[i], d) for i, (_, d) in enumerate(data)]
    colors = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]

    print(f"{'algo':<6}{'peakF':>7}{'peakTh':>8}{'overshoot':>11}{'rise':>7}{'settle':>7}{'ssErr':>8}{'th@settle':>11}")
    for name, d in data:
        m = metrics(d, args.x_step, args.t_step)
        print(f"{name:<6}{m['peak_F']:7.2f}{m['peak_theta']:8.4f}"
              f"{m['overshoot_pct']:10.1f}%{m['rise_s']:7.3f}{m['settle_s']:7.3f}"
              f"{m['ss_err']:8.4f}{m['theta_after_settle']:11.4f}")

    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for i, (name, d) in enumerate(data):
        c = colors[i % len(colors)]
        axes[0].plot(d["t"], d["x"], color=c, lw=1.6, label=f"{name}")
        axes[0].plot(d["t"], d["xref"], "k--", lw=0.8, alpha=0.6)
        axes[1].plot(d["t"], d["theta"], color=c, lw=1.6, label=f"{name}")
    axes[0].set_ylabel("cart position x [m]")
    axes[0].axhline(args.x_step, color="k", ls=":", lw=0.8)
    axes[1].set_ylabel("pole angle theta [rad]")
    axes[1].set_xlabel("time [s]")
    axes[1].axhline(0, color="k", lw=0.5, alpha=0.5)
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend(loc="best", fontsize=9)
    axes[0].set_title(f"Step response  x_ref: 0 -> {args.x_step} m at t={args.t_step}s")
    fig.tight_layout()

    out = args.out if os.path.isabs(args.out) else os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=130)
    print("[fig]", out)


if __name__ == "__main__":
    main()

