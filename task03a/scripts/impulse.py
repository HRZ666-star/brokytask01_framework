"""分析脉冲扰动实验（在 t_kick 时刻给摆杆一个短力矩冲量），出指标与图。

用法：
  python scripts/impulse.py data/sim_impulse.csv --t-kick 3.0 -o docs/figs/impulse.png
  python scripts/impulse.py data/sim_impulse_03.csv data/sim_impulse_06.csv -o docs/figs/impulse_cmp.png
"""

import sys
import csv
import math
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TH_DEG = 180.0 / math.pi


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


def analyze(d, t_kick, th_ok_deg=5.0):
    """返回脉冲扰动后的指标。"""
    t, x, th = d["t"], d["x"], d["theta"]
    idx = [i for i, ti in enumerate(t) if ti >= t_kick]
    if not idx:
        raise SystemExit("时间窗里没有数据（t_kick 太大？）")
    th_k = [th[i] for i in idx]
    x_k = [x[i] for i in idx]
    F_k = [d["F"][i] for i in idx]
    t_k = [t[i] for i in idx]

    base = max(abs(th[i]) for i in range(len(t)) if t[i] < t_kick)

    pk = max(range(len(th_k)), key=lambda i: abs(th_k[i]))
    m = {
        "theta_base_deg": base * TH_DEG,
        "peak_deg": abs(th_k[pk]) * TH_DEG,
        "peak_t": t_k[pk] - t_kick,
        "max_x_cm": max(abs(v) for v in x_k) * 100.0,
        "peak_F": max(abs(v) for v in F_k),
        "theta_end_deg": abs(th[-1]) * TH_DEG,
    }

    # 恢复到 ±5° 之内的最后时刻（其后一直保持）；从未超出则记为 0
    ok = t_kick
    for i, ti in enumerate(t_k):
        if abs(th_k[i]) > th_ok_deg / TH_DEG:
            ok = ti
    m["recover_s"] = ok - t_kick

    # 更严的收敛：θ 回到 ±1° 内、x 回到 ±1 cm 内的最后时刻
    last_th, last_x = t_kick, t_kick
    for i, ti in enumerate(t_k):
        if abs(th_k[i]) > 1.0 / TH_DEG:
            last_th = ti
        if abs(x_k[i]) > 0.01:
            last_x = ti
    m["settle_th_s"] = last_th - t_kick
    m["settle_x_s"] = last_x - t_kick

    # 峰值之后的过零次数（判断振荡几个来回）
    crossings = 0
    for i in range(pk + 1, len(th_k) - 1):
        if th_k[i] == 0:
            continue
        if th_k[i] * th_k[i - 1] < 0:
            crossings += 1
    m["crossings"] = crossings
    return m, t_k, th_k, x_k, F_k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csvs", nargs="+")
    ap.add_argument("--t-kick", type=float, default=3.0)
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--labels", default=None, help="逗号分隔的曲线名，按 csv 顺序")
    args = ap.parse_args()

    print(f"{'csv':<24}{'peak_th':>8}{'t_peak':>8}{'max|x|cm':>10}{'peakF':>7}{'settle_th':>10}{'settle_x':>9}{'end_th':>7}")
    series = []
    for p in args.csvs:
        d = load(p)
        m, t_k, th_k, x_k, F_k = analyze(d, args.t_kick)
        name = p.replace("\\", "/").split("/")[-1].replace(".csv", "").replace("sim_", "")
        if args.labels:
            labels = [s.strip() for s in args.labels.split(",")]
            if len(labels) != len(args.csvs):
                raise SystemExit(f"--labels 给了 {len(labels)} 个，但 csv 有 {len(args.csvs)} 个")
            name = labels[len(series)]
        print(f"{name:<24}{m['peak_deg']:>8.2f}{m['peak_t']:>8.2f}{m['max_x_cm']:>10.2f}"
              f"{m['peak_F']:>7.2f}{m['settle_th_s']:>10.2f}{m['settle_x_s']:>9.2f}{m['theta_end_deg']:>7.2f}")
        series.append((name, t_k, th_k, x_k, F_k))

    if args.out:
        fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 1.4, 1.0]})
        for name, t_k, th_k, x_k, F_k in series:
            axes[0].plot(t_k, [v * TH_DEG for v in th_k], lw=1.6, label=name)
            axes[1].plot(t_k, [v * 100 for v in x_k], lw=1.4, label=name)
            axes[2].plot(t_k, F_k, lw=1.2, label=name)

        axes[0].axhline(0, color="k", lw=0.6, ls=":")
        for s in (5, -5):
            axes[0].axhline(s, color="gray", lw=0.8, ls="--", alpha=0.7)
        axes[0].annotate("kick", xy=(args.t_kick, 0), xytext=(args.t_kick + 0.15, -9),
                         arrowprops=dict(arrowstyle="->", lw=1.0), fontsize=10)
        axes[0].set_ylabel("pole angle θ [deg]")
        axes[0].set_title(f"Impulse disturbance at t = {args.t_kick:.1f} s")
        axes[1].set_ylabel("cart position x [cm]")
        axes[2].set_ylabel("force F [N]")
        axes[2].set_xlabel("time [s]")
        for ax in axes:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=9, loc="best")
        fig.tight_layout()
        fig.savefig(args.out, dpi=130)
        print(f"[fig] {args.out}")


if __name__ == "__main__":
    main()

