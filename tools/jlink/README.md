# 烧录 / 探针脚本（J-Link）

配合 `JLink.exe`（SEGGER）使用，命令形如：

```powershell
JLink -CommanderScript tools\jlink\jlink_flash_system.jlink
```

| 脚本 | 用途 |
|---|---|
| `jlink_flash_system.jlink` | 烧 `build-system/firmware.hex`（六任务固件） |
| `jlink_flash_imu.jlink` | 烧 `build-imu-task/firmware.hex`（IMU 任务固件） |
| `jlink_probe.jlink` / `jlink_probe2.jlink` | 连接目标、读内核寄存器，确认没跑飞 |
| `jlink_probe_servo.jlink` | 查 TIM3 寄存器，确认 PA6 上的 50 Hz PWM 真的在输出 |
| `jlink_pwm_probe.jlink` | 同上，针对 PA7 第二路（任务 02） |
| `jlink_reset.jlink` / `reset_f103.jlink` | 复位并 halt，方便重新烧 |

注意：

- 脚本里的器件型号与接口是 `STM32F103C8` + SWD；换板子要改 `device` 行。
- 用 `jlink_probe_servo.jlink` 只能证明**波形在输出**，不能证明舵机在转——
  舵机是否转动以 `docs/media/task02/*.mp4` 为准。

## 串口

| 脚本 | 用途 |
|---|---|
| `serial/send_frames.ps1` | 通过 COM 口按协议发命令帧（含 CRC），可批量发 |
| `serial/pa02-frames.bat` | 拍 02（命令帧 + CRC）演示时用的快捷入口 |
| `serial/com6_capture.txt` | 一次实际抓包记录，作为协议解析的对照样本 |
