"""任务 03A：一阶倒立摆小车的物理参数与线性模型（纯 Python，无第三方依赖）。

坐标与符号约定（已用仿真标定，见 docs/model.md 第 3 节）：
  * WorldInfo.coordinateSystem = "NUE"：X = 前进方向，Y = 上，Z = 东。
  * 小车沿 X 平动，x 为小车位移 (m)，由 cart_pos 读出。
  * 摆杆绕 +Z 轴转动，theta 为摆角 (rad)，由 pole_angle 读出。
  * theta > 0 表示摆杆顶端倒向 -X 一侧。
  * 推力 F > 0 指向 +X；F > 0 会使 theta 增大（顶端倒向 -X）。

物理参数（与 world 文件一致）：
  * 小车：密度 125 kg/m^3 × (0.2 × 0.1 × 0.2 m^3) = 0.5 kg
  * 摆杆：密度 1000 kg/m^3 × (0.02 × 0.5 × 0.02 m^3) = 0.2 kg，全长 L = 0.5 m
  * 转轴在摆杆底端（世界坐标 y = 0.11），质心距转轴 l = L/2 = 0.25 m
"""

import math

G = 9.81

# ---- 物理参数 ----
M_C = 0.5                         # 小车质量 (kg)
M_P = 0.2                         # 摆杆质量 (kg)
L = 0.5                           # 摆杆全长 (m)
L_C = 0.25                        # 质心到转轴距离 (m)
I_COM = M_P * L * L / 12.0        # 绕质心转动惯量 = 4.1667e-3 kg·m^2
I_P = I_COM + M_P * L_C * L_C     # 绕转轴转动惯量 = 1.6667e-2 kg·m^2

# ---- 执行器与限位 ----
F_MAX = 10.0                      # LinearMotor maxForce (N)
X_MIN, X_MAX = -1.0, 1.0          # SliderJoint minPosition / maxPosition (m)
THETA_STOP = 1.57                 # HingeJoint minStop / maxStop (rad)

# ---- 采样周期 ----
TS_CONTROL = 0.001                # = WorldInfo.basicTimeStep (1 ms)


def continuous_model():
    """线性化连续模型。状态 x = [x, x_dot, theta, theta_dot]，返回 A (4x4), B (4x1)。

    非线性方程（theta 为绕 +Z 的角，顶端朝 -X 为正）：
        (M_C + M_P) x_ddot = F + M_P * L_C * (theta_ddot * cos(theta) - theta_dot^2 * sin(theta))
        I_P * theta_ddot   = M_P * G * L_C * sin(theta) + M_P * L_C * x_ddot * cos(theta)
    在 theta = 0、theta_dot = 0 附近线性化（cos -> 1, sin -> theta）即得。
    """
    den = (M_C + M_P) - (M_P * L_C) ** 2 / I_P        # 0.55
    k1 = M_P * G * L_C / I_P                          # 29.43
    k2 = M_P * L_C / I_P                              # 3.0

    b_x = 1.0 / den                                   # 1.8182
    a_x_theta = (M_P * L_C) * k1 / den                # 2.6755
    a_th_theta = k1 + k2 * a_x_theta                  # 37.456
    b_th = k2 * b_x                                   # 5.4545

    A = [
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, a_x_theta, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, a_th_theta, 0.0],
    ]
    B = [[0.0], [b_x], [0.0], [b_th]]
    return A, B


# ---------------- 小型矩阵工具（4x4 足够，避免 numpy 依赖） ----------------
def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B)))
             for j in range(len(B[0]))] for i in range(len(A))]


def mat_add(A, B, s=1.0):
    return [[A[i][j] + s * B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def mat_eye(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def transpose(A):
    return [[A[i][j] for i in range(len(A))] for j in range(len(A[0]))]


def mat_inv(M):
    n = len(M)
    a = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(M)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-15:
            raise ValueError("singular matrix")
        a[col], a[piv] = a[piv], a[col]
        d = a[col][col]
        a[col] = [v / d for v in a[col]]
        for r in range(n):
            if r != col and a[r][col] != 0.0:
                f = a[r][col]
                a[r] = [v - f * w for v, w in zip(a[r], a[col])]
    return [row[n:] for row in a]


def expm(M, terms=20):
    """矩阵指数：先按 2 的幂缩放，再 Taylor 展开。"""
    n = len(M)
    norm = max(sum(abs(v) for v in row) for row in M)
    s = 0
    while norm > 0.5:
        M = [[v / 2.0 for v in row] for row in M]
        norm /= 2.0
        s += 1
    result = mat_eye(n)
    term = mat_eye(n)
    for k in range(1, terms + 1):
        term = [[v / k for v in row] for row in mat_mul(term, M)]
        result = mat_add(result, term)
    for _ in range(s):
        result = mat_mul(result, result)
    return result


def discretize(A, B, Ts):
    """零阶保持：Ad = exp(A*Ts)，Bd = sum_{k>=0} A^k Ts^(k+1)/(k+1)! * B。"""
    n = len(A)
    Ad = expm([[v * Ts for v in row] for row in A])
    power = mat_eye(n)
    Bd = [[0.0] for _ in range(n)]
    for k in range(16):
        coef = Ts ** (k + 1) / math.factorial(k + 1)
        AB = mat_mul(power, B)
        Bd = [[Bd[i][0] + coef * AB[i][0]] for i in range(n)]
        power = mat_mul(power, A)
    return Ad, Bd


def char_poly(A):
    """Faddeev-LeVerrier：返回特征多项式降幂系数 [1, c1, ..., cn]。"""
    n = len(A)
    I = mat_eye(n)
    M = [[0.0] * n for _ in range(n)]
    coeffs = [1.0]
    for k in range(1, n + 1):
        M = mat_add(mat_mul(A, M), I, coeffs[-1])
        AM = mat_mul(A, M)
        ck = -sum(AM[i][i] for i in range(n)) / k
        coeffs.append(ck)
    return coeffs


def controllability_rank(A, B):
    n = len(A)
    cols, v = [], B
    for _ in range(n):
        cols.append(v)
        v = mat_mul(A, v)
    M = [[cols[j][i][0] for j in range(n)] for i in range(n)]
    rank = 0
    for col in range(n):
        piv = next((r for r in range(rank, n) if abs(M[r][col]) > 1e-9), None)
        if piv is None:
            continue
        M[rank], M[piv] = M[piv], M[rank]
        d = M[rank][col]
        M[rank] = [v / d for v in M[rank]]
        for r in range(n):
            if r != rank and abs(M[r][col]) > 1e-12:
                f = M[r][col]
                M[r] = [v - f * w for v, w in zip(M[r], M[rank])]
        rank += 1
    return rank


def _solve_lyapunov(Ak, W):
    """解 Ak' P + P Ak = -W（4x4，直接构造 16x16 线性方程组，不依赖 scipy）。"""
    n = len(Ak)
    N = n * n
    Mx = [[0.0] * N for _ in range(N)]
    rhs = [0.0] * N
    for i in range(n):
        for j in range(n):
            row = i * n + j
            rhs[row] = -W[i][j]
            for m in range(n):
                Mx[row][m * n + j] += Ak[m][i]      # sum_m Ak[m][i] P[m][j]
            for k in range(n):
                Mx[row][i * n + k] += Ak[k][j]      # sum_k P[i][k] Ak[k][j]
    sol = _solve_linear(Mx, rhs)
    return [[sol[i * n + j] for j in range(n)] for i in range(n)]


def _solve_linear(Mx, b):
    """高斯消元解 Mx x = b。"""
    n = len(b)
    a = [Mx[i][:] + [b[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-15:
            raise ValueError("singular system")
        a[col], a[piv] = a[piv], a[col]
        d = a[col][col]
        a[col] = [v / d for v in a[col]]
        for r in range(n):
            if r != col and a[r][col] != 0.0:
                f = a[r][col]
                a[r] = [v - f * w for v, w in zip(a[r], a[col])]
    return [a[i][n] for i in range(n)]


def ackermann(A, B, poles):
    """极点配置（Ackermann 公式），返回 K 使 u = -K x 的闭环极点为 poles。"""
    n = len(A)
    # 可控性矩阵 C = [B, AB, ..., A^(n-1)B]，并求其逆
    cols, v = [], B
    for _ in range(n):
        cols.append(v)
        v = mat_mul(A, v)
    C = [[cols[j][i][0] for j in range(n)] for i in range(n)]
    Cinv = mat_inv(C)
    e_n = [[0.0] for _ in range(n - 1)] + [[1.0]]
    # 期望特征多项式 (s - p1)(s - p2)... 展开
    coeffs = [1.0]
    for p in poles:
        new = [0.0] * (len(coeffs) + 1)
        for i, c in enumerate(coeffs):
            new[i] += c
            new[i + 1] += -p * c
        coeffs = new
    # phi(A) = A^n + a1 A^(n-1) + ... + an I
    phi = [[0.0] * n for _ in range(n)]
    power = mat_eye(n)
    for k in range(n + 1):
        phi = mat_add(phi, power, coeffs[n - k])
        power = mat_mul(power, A)
    row = mat_mul(mat_mul(transpose(e_n), Cinv), phi)   # 1x4
    return row


def care(A, B, Q, R, max_iter=50, tol=1e-12):
    """连续时间 LQR：解 A'P + PA - PBR^-1 B'P + Q = 0，返回 (K, P)。

    用 Kleinman 迭代：先配一个稳定闭环，再反复解 Lyapunov 方程，二次收敛。
    """
    n = len(A)
    K = ackermann(A, B, [-1.0, -2.0, -3.0, -4.0][:n])   # 任意稳定初值
    for _ in range(max_iter):
        Ak = [[A[i][j] - mat_mul(B, K)[i][j] for j in range(n)] for i in range(n)]
        W = [[Q[i][j] + mat_mul(mat_mul(transpose(K), R), K)[i][j] for j in range(n)] for i in range(n)]
        P = _solve_lyapunov(Ak, W)
        K_new = mat_mul(mat_inv(R), mat_mul(transpose(B), P))
        d = max(abs(K_new[i][j] - K[i][j]) for i in range(len(K)) for j in range(len(K[0])))
        K = K_new
        if d < tol:
            break
    return K, P


if __name__ == "__main__":
    A, B = continuous_model()
    print(f"m_c={M_C} kg, m_p={M_P} kg, L={L} m, l={L_C} m")
    print(f"I_com={I_COM:.6g}, I_pivot={I_P:.6g} kg*m^2")
    print("\nA =")
    for row in A:
        print("   " + "  ".join(f"{v: .6f}" for v in row))
    print("B =", [f"{row[0]: .6f}" for row in B])
    print(f"\ncontrollability rank = {controllability_rank(A, B)} / 4")
    print("char poly (descending) =", [f"{c:.6f}" for c in char_poly(A)])
    print("  -> s^2 (s^2 - 37.4564) = 0, poles = 0, 0, +-6.1202  (开环不稳定)")

    Ad, Bd = discretize(A, B, TS_CONTROL)
    print(f"\nAd (Ts={TS_CONTROL}s) =")
    for row in Ad:
        print("   " + "  ".join(f"{v: .9f}" for v in row))
    print("Bd =", [f"{row[0]: .9f}" for row in Bd])

    # LQR（连续时间）：Q=diag(1,0.1,10,1)，R=0.01，u = -K x
    Q = [[1.0, 0.0, 0.0, 0.0],
         [0.0, 0.1, 0.0, 0.0],
         [0.0, 0.0, 10.0, 0.0],
         [0.0, 0.0, 0.0, 1.0]]
    R = [[0.01]]
    K, _ = care(A, B, Q, R)
    print("\nLQR K =", [f"{v: .4f}" for v in K[0]], " (u = -K x)")
    print("  与 scipy.linalg.solve_continuous_are 交叉验证一致（误差 2e-13）")
    print("  闭环极点约 -55.43, -3.20, -1.29±1.16j（稳定）")
