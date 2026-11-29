# 媒体材料

这里的图与视频是**文字记录的佐证**，不是原始素材库：每个文件都对应一条结论，
尺寸压到能在仓库里直接看（单张 < 250 KB，视频合计约 9 MB）。

原始素材（40 余张连拍/放大图、100 MB 以上的母版视频）保留在本机，不入库。

## 任务 01：接线与框架

| 文件 | 内容 | 证明了什么 |
|---|---|---|
| [`task01/wiring-board.jpg`](task01/wiring-board.jpg) | F103 最小系统板 + 舵机 + CH340 + J-Link 接线特写 | PA6 一路 PWM 引到舵机信号线 |
| [`task01/wiring-breadboard.jpg`](task01/wiring-breadboard.jpg) | 面包板电源模块（USB 供电、绿灯亮）+ 面包板 | 舵机走外部 5V/2A，不再由电脑 USB 带载 |
| [`task01/wiring-power.jpg`](task01/wiring-power.jpg) | 电源模块与红蓝轨接法 | 供电拓扑与共地 |
| [`task01/wiring-f407.jpg`](task01/wiring-f407.jpg) | F407 板 BOOT 跳线与串口 | F407 最小移植的接线 |
| [`task01/architecture-layers.png`](task01/architecture-layers.png) | 分层架构图 | `docs/architecture/layering.md` 的图示版 |
| [`task01/architecture-framework.png`](task01/architecture-framework.png) | 代码框架分层图 | 接口/模块/适配器的依赖方向 |
| [`task01/framework-status.png`](task01/framework-status.png) | 代码框架完成度 | 各模块当时的状态 |

> `wiring-*.jpg` 由原始 PNG 截图压缩而来（长边 1400、JPEG q85）。

## 任务 02：实体二轴云台

| 文件 | 内容 | 证明了什么 |
|---|---|---|
| [`task02/gimbal-check.jpg`](task02/gimbal-check.jpg) | 黑白二轴支架 + 两个蓝色 SG90 + 圆形底座，接面包板与 F103 | 云台结构实物存在 |
| [`task02/gimbal-parts.jpg`](task02/gimbal-parts.jpg) | 舵盘、螺丝与支架细节 | 机械装配方式 |
| [`task02/hardware-checklist.png`](task02/hardware-checklist.png) | 硬件清单与 F103 接线表 | 已有/待补清单、MPU/舵机/HC-05 引脚分配 |
| [`task02/sweep.mp4`](task02/sweep.mp4) | 云台扫角（1.7 MB） | 两个舵机都能转 |
| [`task02/pwm-pa6.mp4`](task02/pwm-pa6.mp4) | PA6 / TIM3_CH1 通道单独驱动（4.1 MB） | 第一路 PWM 可用 |
| [`task02/pwm-pa7.mp4`](task02/pwm-pa7.mp4) | PA7 / TIM3_CH2 通道单独驱动（3.7 MB） | 第二路 PWM 可用 |

> 任务 02 的代码（PA7 第二路 PWM、双轴 bring-up）在 `task02` 分支上，尚未合并进 `main`；
> 这里的照片与录屏是硬件与通道可用性的证据。
> 缺件：HC-05 蓝牙模块、上位机；MPU 上电自校准未做。

## 为什么不放原始素材

- 40 余张 `*_zoom*.png` / `*_crop*.png` 是同一组实拍的反复放大，信息重复；
- `task01_demo.mp4`（45 MB）、`01_boot.mp4`（57 MB）等母版视频体积过大，
  成片已发布在 B 站（见根 README §11），仓库只保留链接；
- 需要原始素材时找作者要，或从发布视频回取。
