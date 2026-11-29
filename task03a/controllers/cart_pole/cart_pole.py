"""cart_pole: 阶段 3 —— 平衡控制（串级 PD / LQR 可切换）。

两套算法共用同一套骨架，只有"算 F"的那一行不同，保证对比公平：
  pd  : 外环位置 -> 期望倾角 theta_ref -> 内环角度 -> 推力 F
  lqr : F = -K (state - reference)，K 由 Riccati 方程解出

符号约定（见 docs/model.md）：
  theta > 0  = 摆杆顶端倒向 -X
  F > 0      = 小车沿 +X 加速，同时使 theta 增大

调参入口：
  - 直接改下面的常量；
  - 或在 task03a/data/tune.json 里写同样的键覆盖它们（方便批量扫参）。
"""

import json
import math
import os
import sys

from controller import Robot

# ============================ 可调参数 ============================
ALGO = "pd"                    # "pd" 或 "lqr"

# 串级 PD（第 1 轮调参可从这组出发：调节时间 2.32 s、峰值力 1.81 N）
KX = 0.18                      # 外环：位置误差 -> 期望倾角
KDX = 0.20                     # 外环：速度阻尼
KTH = 30.0                     # 内环：角度误差 -> 推力
KDTH = 8.0                     # 内环：角速度阻尼
KIX = 0.0                      # 位置积分（0 = 关闭），抗饱和用 back-calculation

# LQR
Q_WEIGHTS = (1.0, 0.1, 10.0, 1.0)   # diag(x, xdot, theta, thetadot)
R_WEIGHT = 0.01

# 场景
X_STEP = 0.3                   # 阶跃目标 [m]
T_STEP = 1.0                   # 阶跃时刻 [s]
T_KICK = 3.0                   # 脉冲扰动时刻 [s]
KICK_TORQUE = 0.0              # 扰动力矩 [N·m]，0 = 不扰动（作用于摆杆）
KICK_FORCE = 0.0               # 扰动力 [N]，0 = 不扰动（作用于小车，标准"脉冲扰动"）
KICK_DURATION = 0.02           # 扰动持续时间 [s]
T_END = 6.0                    # 仿真结束 [s]
KICK_ANGLE = 0.03              # 初始倾角（用 pole_motor 推出来）
KICK_TIME = 0.04               # 推出初始倾角所用时间 [s]
F_MAX = 10.0                   # 推力限幅 [N]
LOG_EVERY = 0.01               # 记录间隔 [s]
# =================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
TUNE_FILE = os.path.join(HERE, "..", "..", "data", "tune.json")
LOG_FILE = os.path.join(HERE, "..", "..", "data", "sim.csv")


def load_tune(path):
    """读取 data/tune.json 里的覆盖项；文件不存在就返回空字典。"""
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        print(f"[tune] loaded overrides from {path}: {data}", flush=True)
        return data
    except Exception as e:                       # noqa: BLE001
        print(f"[tune] failed to read {path}: {e}", flush=True)
        return {}


def build_lqr_gain():
    """用 model.py 现算 LQR 增益；算不出来就退回文件末尾的硬编码值。"""
    try:
        import model
        A, B = model.continuous_model()
        n = 4
        Q = [[Q_WEIGHTS[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        K, _ = model.care(A, B, Q, [[R_WEIGHT]])
        return K[0]
    except Exception as e:                       # noqa: BLE001
        print(f"[lqr] model.py unavailable ({e}), using hardcoded gain", flush=True)
        return [-10.0, -11.8665, 71.0314, 15.1775]


def parse_cli_args(argv):
    """解析 Webots 的 controllerArgs，形如 --algo pd --kick-force 4 --kick-duration 0.1。

    命令行参数优先级高于 data/tune.json，tune.json 又高于文件里的默认值。
    """
    keymap = {
        "algo": "algo", "kx": "kx", "kdx": "kdx", "kth": "kth", "kdth": "kdth",
        "kix": "kix", "x-step": "x_step", "t-step": "t_step", "t-kick": "t_kick",
        "kick-torque": "kick_torque", "kick-force": "kick_force",
        "kick-duration": "kick_duration", "t-end": "t_end", "f-max": "f_max",
    }
    floats = {"kx", "kdx", "kth", "kdth", "kix", "x_step", "t_step", "t_kick",
              "kick_torque", "kick_force", "kick_duration", "t_end", "f_max"}
    out = {}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if not tok.startswith("--"):
            i += 1
            continue
        raw = tok[2:]
        if "=" in raw:
            raw, val = raw.split("=", 1)
            i += 1
        else:
            val = argv[i + 1] if i + 1 < len(argv) else ""
            i += 2
        key = keymap.get(raw.lower())
        if key is None:
            continue
        out[key] = val if key == "algo" else float(val)
    if out:
        print(f"[args] controllerArgs overrides: {out}", flush=True)
    return out


def main():
    global ALGO, KX, KDX, KTH, KDTH, KIX, X_STEP, T_STEP, T_KICK
    global KICK_TORQUE, KICK_FORCE, KICK_DURATION, T_END, F_MAX, Q_WEIGHTS, R_WEIGHT

    tune = load_tune(TUNE_FILE)
    tune.update(parse_cli_args(sys.argv[1:]))
    ALGO = tune.get("algo", ALGO)
    KX = tune.get("kx", KX)
    KDX = tune.get("kdx", KDX)
    KTH = tune.get("kth", KTH)
    KDTH = tune.get("kdth", KDTH)
    KIX = tune.get("kix", KIX)
    X_STEP = tune.get("x_step", X_STEP)
    T_STEP = tune.get("t_step", T_STEP)
    T_KICK = tune.get("t_kick", T_KICK)
    KICK_TORQUE = tune.get("kick_torque", KICK_TORQUE)
    KICK_FORCE = tune.get("kick_force", KICK_FORCE)
    KICK_DURATION = tune.get("kick_duration", KICK_DURATION)
    T_END = tune.get("t_end", T_END)
    F_MAX = tune.get("f_max", F_MAX)
    if "q" in tune:
        Q_WEIGHTS = tuple(tune["q"])
    if "r" in tune:
        R_WEIGHT = tune["r"]

    robot = Robot()
    dt_ms = int(robot.getBasicTimeStep())
    dt = dt_ms / 1000.0

    motor = robot.getDevice("cart_motor")
    cart_sensor = robot.getDevice("cart_pos")
    pole_sensor = robot.getDevice("pole_angle")
    pole_motor = robot.getDevice("pole_motor")
    cart_sensor.enable(dt_ms)
    pole_sensor.enable(dt_ms)

    K = build_lqr_gain() if ALGO == "lqr" else None
    print(f"[cfg] algo={ALGO} KX={KX} KDX={KDX} KTH={KTH} KDTH={KDTH} KIX={KIX} "
          f"x_step={X_STEP} t_step={T_STEP} kick={KICK_TORQUE}@{T_KICK} Fmax={F_MAX}", flush=True)
    if ALGO == "lqr":
        print(f"[cfg] LQR K = {['%.4f' % v for v in K]}  (Q={Q_WEIGHTS}, R={R_WEIGHT})", flush=True)

    log = open(LOG_FILE, "w", encoding="utf-8")
    log.write("t,x,xdot,theta,thetadot,xref,F,theta_ref\n")

    x_prev, th_prev = cart_sensor.getValue(), pole_sensor.getValue()
    xdot = thdot = 0.0
    x_int = 0.0
    released = False
    next_log = 0.0

    f_peak = 0.0
    th_peak = 0.0

    while robot.step(dt_ms) != -1:
        t = robot.getTime()
        x = cart_sensor.getValue()
        th = pole_sensor.getValue()
        th = math.atan2(math.sin(th), math.cos(th))
        x_ref = X_STEP if t >= T_STEP else 0.0

        if not released:
            if t < KICK_TIME:
                pole_motor.setPosition(KICK_ANGLE)
            else:
                pole_motor.setAvailableTorque(0.0)
                released = True
            x_prev, th_prev = x, th
            continue

        # ---- 状态估计：有限差分 + 一阶低通 ----
        xd_raw = (x - x_prev) / dt
        thd_raw = (th - th_prev) / dt
        a = 0.3
        xdot += a * (xd_raw - xdot)
        thdot += a * (thd_raw - thdot)
        x_prev, th_prev = x, th

        if KICK_TORQUE and T_KICK <= t < T_KICK + KICK_DURATION:
            pole_motor.setAvailableTorque(999.0)
            pole_motor.setTorque(KICK_TORQUE)
        elif released:
            pole_motor.setAvailableTorque(0.0)

        # ---------------- 控制律 ----------------
        theta_ref = 0.0
        if ALGO == "lqr":
            e = (x - x_ref, xdot, th, thdot)
            F = -sum(K[i] * e[i] for i in range(4))
        else:
            theta_ref = KX * (x - x_ref) + KDX * xdot
            x_int += (x - x_ref) * dt
            F = KTH * (theta_ref - th) + KDTH * (0.0 - thdot) + KIX * x_int

        # 限幅 + 抗饱和：饱和时按超出量回退积分
        F_sat = max(-F_MAX, min(F_MAX, F))
        if KIX:
            x_int -= KIX * (F_sat - F) * dt / max(KIX, 1e-9) * 0.5
            x_int = max(-5.0, min(5.0, x_int))

        # 小车上的脉冲扰动（叠加在控制力上，代表一次"推一把"）
        F_apply = F_sat
        if KICK_FORCE and T_KICK <= t < T_KICK + KICK_DURATION:
            F_apply = F_sat + KICK_FORCE
        motor.setForce(F_apply)

        f_peak = max(f_peak, abs(F_sat))
        th_peak = max(th_peak, abs(th))

        if t >= next_log:
            log.write(f"{t:.3f},{x:.5f},{xdot:.5f},{th:.5f},{thdot:.5f},"
                      f"{x_ref:.3f},{F_apply:.4f},{theta_ref:.5f}\n")
            next_log += LOG_EVERY

        if t >= T_END:
            break

    log.close()
    print(f"[done] t={t:.2f}s peak|F|={f_peak:.2f}N peak|theta|={th_peak:.4f}rad "
          f"final x={x:+.4f}m theta={th:+.4f}rad  log={LOG_FILE}", flush=True)


if __name__ == "__main__":
    main()
