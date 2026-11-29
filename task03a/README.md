# 任务 03 · 一阶倒立摆小车的建模与控制（Webots 仿真）

在 Webots 中搭建小车—摆杆（一阶倒立摆）系统，完成参数标定、动力学建模、控制框图设计，
并实现 **串级 PD** 与 **LQR** 两种控制算法做对比，给出阶跃、脉冲扰动、参数摄动三组响应曲线。

## 快速开始

```bash
# 需要 Webots R2023b 及以上（脚本会自动在 C:\Program Files\Webots、各盘 Webots* 目录里找 webots.exe；
# 找不到时设环境变量：$env:WEBOTS = 'D:\WebotsR2023b\msys64\mingw64\bin\webots.exe'）
# 无头跑一次 0.3 m 阶跃，输出 data/sim.csv
pwsh task03a/scripts/run_sim.ps1 -Port 1430

# 换一组参数（PD，写入 data/tune.json 后自动删除）
pwsh task03a/scripts/run_sim.ps1 -Tune '{"algo":"pd","kx":0.18}' -Port 1431

# 切到 LQR
pwsh task03a/scripts/run_sim.ps1 -Tune '{"algo":"lqr"}' -Port 1432
```

也可以直接用 Webots GUI 打开 `task03a/worlds/cart_pole.wbt` 后点播放。

## 演示与录屏（三个独立世界，各开一次即可）

三个场景做成了三个世界文件，**打开哪个就录哪段**，不需要改代码或配置：

| 世界文件 | 场景 | 预期画面 |
|---|---|---|
| `worlds/cart_pole_step.wbt` | ① 阶跃响应（PD，无扰动） | 车先退后进，停在 0.30 m，最大倾角 2.6° |
| `worlds/cart_pole_kick.wbt` | ② 受扰恢复（PD + t=3 s 推 4 N × 0.1 s） | 3 s 时整车抖一下、杆摆到 3.5°，1 秒多自行回正 |
| `worlds/cart_pole_lqr.wbt` | ③ LQR 阶跃 | 杆更直（2.15°），到位稍慢，有轻微超调 |

差别靠 world 里 `Robot { controllerArgs [...] }` 传给控制器（`cart_pole.py` 的 `parse_cli_args`），
命令行参数优先级高于 `data/tune.json`，所以即使 `data/tune.json` 残留也不影响。

录制：**File → Make Movie…**，MP4 / 1280×720 / 30 fps，仿真速度 1.0×，录到 t ≈ 6 s 后暂停即自动保存。

### 录屏文件

| 视频 | 内容 | 时长 | 大小 |
|---|---|---|---|
| [`docs/video/step.mp4`](docs/video/step.mp4) | ① 阶跃响应（PD） | 11 s | 2.8 MB |
| [`docs/video/kick.mp4`](docs/video/kick.mp4) | ② 受扰恢复（3 s 时推 4 N × 0.1 s） | 23 s | 4.6 MB |
| [`docs/video/lqr.mp4`](docs/video/lqr.mp4) | ③ LQR 阶跃 | 20 s | 5.4 MB |

> 若想用命令行复现同样效果：
> `pwsh task03a/scripts/run_sim.ps1 -World task03a/worlds/cart_pole_kick.wbt -Port 1451`
>
> 注意：Webots 里 **Ctrl+S 是“保存文本文件”**，保存世界要用 **Ctrl+Shift+S**；
> 录屏时请不要保存世界，否则会把仿真运行状态（关节角度、速度）写回 world 文件。

`scripts/demo.ps1` 是旧的“同一世界 + 切 tune.json”方式，仍然可用（`-Mode step|kick|lqr|off`）。

## 目录

| 路径 | 内容 |
|---|---|
| `worlds/cart_pole.wbt` | 世界文件：小车、摆杆、滑块关节 + 铰链关节、两个位置传感器、相机视角 |
| `controllers/cart_pole/cart_pole.py` | 控制主程序：PD / LQR 可切换，含扰动注入与 CSV 记录 |
| `controllers/cart_pole/model.py` | 建模：A/B 矩阵、离散化、可控性、LQR（Kleinman 迭代，纯标准库） |
| `scripts/run_sim.ps1` | 无头启动仿真，参数经 `data/tune.json` 注入 |
| `scripts/plot.py` | 阶跃响应指标与对比图 |
| `scripts/impulse.py` | 脉冲扰动指标与三联图 |
| `scripts/blockdiagram.py` | 控制框图（matplotlib 绘制） |
| `scripts/animate.py` | 从 CSV 渲染 GIF 动画（不依赖 Webots 渲染） |
| `scripts/make_report.py` | 生成开发报告（`docs/report.docx` → 导出 `docs/report.pdf`） |
| `data/` | 全部实验 CSV |
| `docs/model.md` | 建模与调参全记录（开发过程原始记录） |
| `docs/report.pdf` | 开发报告（PDF；Word 源文件不入库，可用 `scripts/make_report.py` 重新生成） |

## 系统参数

| 部件 | 几何 | 质量 |
|---|---|---|
| 小车 | 0.20 × 0.10 × 0.20 m | 0.50 kg |
| 摆杆 | 0.02 × 0.50 × 0.02 m | 0.20 kg |
| 地面 | 4 × 0.1 × 4 m | 静态 |

滑块行程 ±1 m，推力限幅 ±10 N，控制周期 1 ms，铰点位于小车中心上方 0.06 m，摆杆质心距铰点 0.25 m。

## 模型

状态取 `[x, ẋ, θ, θ̇]`，在 θ = 0 处线性化：

```
A = [[0, 1, 0,        0      ],
     [0, 0, 2.675455,  0      ],
     [0, 0, 0,        1      ],
     [0, 0, 37.456364, 0      ]]
B = [0, 1.818182, 0, 5.454545]ᵀ
```

极点 `0, 0, ±6.1202`，可控性秩 4。推导与标定见 `docs/model.md`。

## 控制算法

**串级 PD**（外环位置 → 期望倾角，内环角度 → 推力）：

```
θ_ref = KX·(x_ref − x) + KDX·ẋ
F     = KTH·(θ_ref − θ) − KDTH·θ̇
```

最终参数 `KX = 0.18, KDX = 0.20, KTH = 30, KDTH = 8`。

**LQR**：`Q = diag(1, 0.1, 10, 1)`，`R = 0.01`，解 Riccati 得
`K = [−10.0000, −11.8665, 71.0314, 15.1775]`，与 `scipy.linalg.solve_continuous_are` 误差 2×10⁻¹³。

## 实测结果

0.3 m 阶跃（6 s）：

| 算法 | 峰值推力 | 最大倾角 | 超调 | 上升 | 调节 | 稳态误差 |
|---|---|---|---|---|---|---|
| 串级 PD | 1.66 N | 2.60° | 0 % | 0.96 s | 3.55 s | 0.5 mm |
| LQR | 3.06 N | 2.15° | 2.9 % | 1.26 s | 3.63 s | 0.1 mm |

脉冲扰动（推小车 2 N / 4 N，持续 0.1 s）：最大倾角 1.43° / 2.93°，1.7 s / 1.9 s 内完全恢复。

参数摄动：摆杆质量 ±50%、小车质量 ±50%、摆杆长度 ±20% 全部稳定；小车质量翻倍时退化最明显
（调节 +38%、2 % 超调、5 mm 误差），摆杆加重到 2 kg 时因执行器饱和失控。

## 两个世界文件的坑

1. **必须显式写 `coordinateSystem "NUE"`**。Webots 默认 ENU（Z 向上），而本工程按 Y 向上建模，
   不声明时摆杆会“水平躺着”，铰链轴与重力平行，重力矩恒为零——表现为摆杆永远不动。
2. **`Solid.translation` 相对父 Solid 原点**，铰链的 `anchor` 只移动转轴位置、不移动子物体。
   摆杆写成 `translation 0 0.25 0` 会让铰点落在杆身内部，实际摆长变成 0.19 m。

这两点在 `docs/model.md` 第 7 节有完整记录。

## 文档

- 开发报告：[`docs/report.pdf`](docs/report.pdf)（含封面、摘要、目录、12 章正文、参考文献、附录；Word 源文件可用 `python scripts/make_report.py` 重新生成）
- 建模与调参记录：`docs/model.md`
