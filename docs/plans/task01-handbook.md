# 任务 01 从零实操手册（Windows）

> 配套：[TASK01_ROADMAP.md](TASK01_ROADMAP.md)（22 步顺序）｜[TASK_ANALYSIS.md](TASK_ANALYSIS.md)（总体分析）
> 本文从“下载 Git”开始，按天给出可复制命令、点击路径、接线表、代码骨架和验收标准。
> 环境假设：Windows 10/11 + PowerShell；STM32F407VET6/IGT6 最小系统板；ST-Link V2；USB-TTL（CH340）。
> 引脚以示例板为准，**最终以你手上的原理图为准**；文中所有“示例引脚”都在 `board.h` 里集中定义，改一处即可。

---

## 0. 准备清单

### 0.1 硬件

| 物品 | 数量 | 说明 |
|---|---|---|
| STM32F407 开发板 | 1 | 确认型号（VET6/IGT6）和晶振频率（8 MHz 或 25 MHz） |
| ST-Link V2 | 1 | 下载/调试 |
| USB-TTL（CH340/CP2102） | 1 | 若板子自带 USB 串口可省 |
| 杜邦线 | 20 根 | 母对母/公对母 |
| MPU6050 模块 | 1 | I2C，地址 0x68（AD0 接地） |
| CAN 收发器（SN65HVD230/TJA1050） | 2 | 双板对测；TJA1050 是 5V，优先 3.3V 的 230 |
| 120 Ω 电阻 | 4 | CAN 两端终端 |
| STM32F103C8T6 最小系统板 | 1 | 移植目标 |
| 5V 电源/充电宝 | 1 | 或 USB 供电 |
| 万用表 | 1 | 上电前测短路 |

### 0.2 软件

| 软件 | 用途 | 是否必须 |
|---|---|---|
| Git for Windows | 版本管理 | 必须 |
| VS Code | 编辑器/调试 | 必须 |
| ARM GNU Toolchain | arm-none-eabi 编译器 | 必须 |
| CMake | 构建 | 必须 |
| Ninja | 构建后端 | 必须 |
| OpenOCD 或 STM32CubeProgrammer | 烧录/调试 | 必须（二选一，建议都装） |
| STM32CubeMX | 生成 HAL 初始化 | 必须（或拿别人生成好的） |
| Python 3.11+ | 串口测试/画图 | 建议 |
| 逻辑分析仪软件 | 抓 UART/CAN/I2C | 有则装 |

---

## 1. 第 1 天上午：安装 Git

### 1.1 下载

打开 <https://git-scm.com/download/win>，页面会自动识别 Windows，点击 **“Click here to download”**，得到 `Git-2.xx.x-64-bit.exe`。

> 下载慢时：用浏览器自带下载/迅雷断点续传；不要用来路不明的“绿色版”。

### 1.2 安装（逐屏选项）

双击安装包，除以下几屏外全部默认：

| 安装页 | 选择 |
|---|---|
| Select Components | 保持默认（Windows Explorer integration、Git LFS、关联 .git*） |
| Default editor | 选 **Use Visual Studio Code as Git's default editor**（若还没装 VS Code，先选 Notepad，后面用命令改） |
| Initial branch | **Override the default branch name for new repositories** → `main` |
| PATH environment | **Git from the command line and also from 3rd-party software**（推荐） |
| SSH executable | **Use bundled OpenSSH** |
| HTTPS transport | **Use the OpenSSL library** |
| Line ending conversions | **Checkout Windows-style, commit Unix-style line endings** |
| Terminal emulator | 默认 **Use MinTTY**（只影响 Git Bash，不影响 PowerShell） |
| Default `git pull` | 默认 **Fast-forward or merge** |
| Credential helper | **Git Credential Manager** |
| Extra options | 默认（Enable file system caching） |

装完后**关掉所有 PowerShell 窗口，重新打开**（PATH 才会生效）。

### 1.3 验证与全局配置

```powershell
git --version
```

应输出 `git version 2.xx.x.windows.1`。然后：

```powershell
git config --global user.name "你的名字"
git config --global user.email "你的邮箱@example.com"
git config --global init.defaultBranch main
git config --global core.autocrlf true
git config --global core.longpaths true
git config --global core.editor "code --wait"
git config --global --list
```

- `core.autocrlf true`：Windows 检出 CRLF、提交 LF，避免全文件 diff。
- `core.longpaths true`：防止深层目录报 `filename too long`。
- `core.editor "code --wait"`：`git commit` 时用 VS Code 写提交信息（需 VS Code 的 `code` 在 PATH）。

**国内网络加速（可选）**：如果你有本地代理（如 7890 端口）：

```powershell
git config --global http.proxy http://127.0.0.1:7890
git config --global https.proxy http://127.0.0.1:7890
# 取消
# git config --global --unset http.proxy
# git config --global --unset https.proxy
```

### 1.4 配置 SSH（推荐，免密推送）

```powershell
ssh-keygen -t ed25519 -C "你的邮箱@example.com"
```

连按三次回车（默认路径、空密码；也可以设密码）。然后复制公钥：

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" | Set-Clipboard
```

- GitHub：右上角头像 → Settings → SSH and GPG keys → New SSH key → 粘贴 → Add。
- Gitee：设置 → SSH 公钥 → 粘贴 → 确定。

测试：

```powershell
ssh -T git@github.com
# 或
ssh -T git@gitee.com
```

看到 `Hi <username>! You've successfully authenticated...` 即成功（第一次会问 `yes/no`，输入 `yes`）。

> 若 22 端口被墙：在 `C:\Users\<你>\.ssh\config` 里加
> ```
> Host github.com
>   HostName ssh.github.com
>   Port 443
>   User git
> ```
> 再 `ssh -T git@github.com`。

### 1.5 Git 常见问题

| 现象 | 原因/解决 |
|---|---|
| `'git' 不是内部或外部命令` | PATH 没生效；重开终端，或手动把 `C:\Program Files\Git\cmd` 加到 PATH |
| `SSL certificate problem` | 公司网络代理拦截；设 `http.sslBackend schannel` 或导入证书，不要直接 `sslVerify false` |
| `filename too long` | `git config --global core.longpaths true` |
| 提交后整个文件都变了 | `core.autocrlf` 没设；统一为 true，重新规范化 |
| `Permission denied (publickey)` | 公钥没加到平台，或 ssh-agent 没起；`ssh -vT git@github.com` 看细节 |

---

## 2. 第 1 天下午：安装编译工具链

### 2.1 VS Code

下载：<https://code.visualstudio.com/> → Windows x64 User Installer。安装时勾选：

- Add "Open with Code" action to Windows Explorer
- **Add to PATH**（重要，`code` 命令要用）

装完打开 VS Code，安装扩展（Ctrl+Shift+X 搜索，或命令行）：

```powershell
code --install-extension ms-vscode.cpptools
code --install-extension ms-vscode.cmake-tools
code --install-extension marus25.cortex-debug
code --install-extension eamodio.gitlens
code --install-extension ms-vscode.vscode-serial-monitor
```

| 扩展 | 用途 |
|---|---|
| C/C++ | 补全、跳转、调试 |
| CMake Tools | 配置/构建 |
| Cortex-Debug | ARM 调试（配合 OpenOCD/J-Link） |
| GitLens | 看提交历史 |
| Serial Monitor | 串口终端 |

### 2.2 ARM GNU Toolchain（arm-none-eabi）

下载：<https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads>

选择：

1. **Windows (x86_64) hosted cross toolchains**
2. **AArch32 bare-metal target (arm-none-eabi)**
3. 下载 `.exe` 安装包（文件名形如 `arm-gnu-toolchain-13.3.rel1-mingw-w64-i686-arm-none-eabi.exe`）

安装到默认路径（如 `C:\Program Files\Arm GNU Toolchain arm-none-eabi\13.3 rel1`），安装向导里若有 **“Add path to environment variable”** 勾上；没有就手动加 PATH：

- Win+R → `sysdm.cpl` → 高级 → 环境变量 → 用户变量 `Path` → 新建
- 加入 `C:\Program Files\Arm GNU Toolchain arm-none-eabi\13.3 rel1\bin`

**重开 PowerShell**，验证：

```powershell
arm-none-eabi-gcc --version
arm-none-eabi-g++ --version
arm-none-eabi-size --version
```

> 三条都能输出版本号才算成功。`arm-none-eabi-g++` 必须有，否则 C++ 编不了。

### 2.3 CMake

下载：<https://cmake.org/download/> → `cmake-3.xx.x-windows-x86_64.msi`。

安装时选 **Add CMake to the system PATH for all users**（或 current user）。验证：

```powershell
cmake --version
```

### 2.4 Ninja

下载：<https://github.com/ninja-build/ninja/releases> → `ninja-win.zip`。

解压出 `ninja.exe`，放到 `C:\Tools\ninja\`，把该目录加入 PATH。验证：

```powershell
ninja --version
```

> 也可以 `winget install Ninja-build.Ninja`，但装完要确认 PATH。

### 2.5 OpenOCD（烧录/调试）

下载 xPack 版本：<https://github.com/xpack-dev-tools/openocd-xpack/releases>

选 `xpack-openocd-0.12.x-x-win32-x64.zip`，解压到 `C:\Tools\xpack-openocd`，把 `bin` 加入 PATH。验证：

```powershell
openocd --version
```

> **驱动坑**：OpenOCD 通过 libusb 访问 ST-Link，Windows 上可能需要用 Zadig 把 ST-Link 的驱动替换为 WinUSB。若不想折腾，用下面的 STM32CubeProgrammer 烧录，OpenOCD 只用于调试。

### 2.6 STM32CubeProgrammer（推荐，烧录最稳）

下载：<https://www.st.com/en/development-tools/stm32cubeprog.html>（需注册 myST 账号，免费）。

安装后确认 CLI 存在：

```powershell
& "C:\Program Files\STMicroelectronics\STM32Cube\STM32CubeProgrammer\bin\STM32_Programmer_CLI.exe" --version
```

### 2.7 STM32CubeMX（生成 HAL 初始化）

下载：<https://www.st.com/en/development-tools/stm32cubemx.html>（需 myST 账号）。

安装后首次打开：Help → Manage Embedded Software Packages → **STM32F4** → Install（下载 F4 HAL 包，几百 MB）。

> 没有网络/下载失败：从 GitHub `STMicroelectronics/STM32CubeF4` 下载源码包，手动放到 CubeMX 的仓库目录（`C:\Users\<你>\STM32Cube\Repository`）。

### 2.8 Python（可选，强烈建议）

下载：<https://www.python.org/downloads/windows/> → 3.12.x，安装时勾选 **Add python.exe to PATH**。

```powershell
python --version
pip install pyserial matplotlib
```

### 2.9 一键环境检查

在 `C:\Work` 下新建 `check_env.ps1`：

```powershell
$checks = @(
  @{ Name = "git";     Cmd = "git --version" },
  @{ Name = "arm-gcc"; Cmd = "arm-none-eabi-gcc --version" },
  @{ Name = "arm-g++"; Cmd = "arm-none-eabi-g++ --version" },
  @{ Name = "cmake";   Cmd = "cmake --version" },
  @{ Name = "ninja";   Cmd = "ninja --version" },
  @{ Name = "openocd"; Cmd = "openocd --version" },
  @{ Name = "python";  Cmd = "python --version" }
)
foreach ($c in $checks) {
  Write-Host "==== $($c.Name) ====" -ForegroundColor Cyan
  try { Invoke-Expression $c.Cmd } catch { Write-Host "NOT FOUND" -ForegroundColor Red }
}
```

运行：

```powershell
powershell -ExecutionPolicy Bypass -File C:\Work\check_env.ps1
```

七项都有版本号，环境就算齐了。

---

## 3. 第 2 天上午：参考代码 + 自己的仓库

### 3.1 拿参考代码（只读，不抄）

```powershell
New-Item -ItemType Directory -Force C:\Work\reference | Out-Null
cd C:\Work\reference
git clone --depth 1 https://github.com/HNUYueLuRM/basic_framework.git
```

GitHub 慢就用 Gitee 镜像：

```powershell
git clone --depth 1 https://gitee.com/hnuyuelurm/basic_framework.git
```

重点读四个地方（各 30 分钟）：

1. `README.md` 的“架构/设计思想/执行顺序”。
2. `.Doc/架构介绍与开发指南.md` 的文件树和命名规范。
3. `bsp/usart/`：`XXXInstance` + `XXXRegister(config)` 的写法。
4. `module/` 里任意一个电机：看它如何“包含 bsp、暴露硬件无关接口”。

> 只学结构和接口设计，不要复制代码。它的 C 风格 `this` 指针、HAL 强耦合正是本题要改掉的。

### 3.2 在 GitHub/Gitee 建空仓库

GitHub：右上角 **+** → New repository：

- Repository name：`rm-framework`
- Public/Private 按需
- **不要**勾选 Add a README / .gitignore / license（保持空仓库）
- Create repository

复制 SSH 地址：`git@github.com:<你的用户名>/rm-framework.git`。

### 3.3 初始化本地仓库

```powershell
New-Item -ItemType Directory -Force C:\Work\rm-framework | Out-Null
cd C:\Work\rm-framework
git init
git remote add origin git@github.com:<你的用户名>/rm-framework.git
```

新建 `.gitignore`：

```gitignore
# build
build/
cmake-build-*/
*.o
*.d
*.elf
*.bin
*.hex
*.map
*.su

# IDE
.vscode/*
!.vscode/settings.json
!.vscode/tasks.json
!.vscode/launch.json
.idea/
*.uvguix.*
*.uvoptx

# OS
.DS_Store
Thumbs.db

# logs / data
*.log
logs/
data/raw/
```

新建 `README.md`：

```markdown
# RM Framework

基于 STM32F407 + FreeRTOS 的嵌入式框架，BSP / Module / Application 三层。

## 硬件
- STM32F407VET6
- ST-Link V2
- MPU6050 / CAN 收发器

## 快速开始
（待补：编译、烧录、串口）

## 文档
- docs/01-architecture.md
- docs/04-porting.md
```

新建 `LICENSE`：如果参考了 basic_framework 的分层思想，保留 MIT 并注明来源；自己的代码也选 MIT 最省事。

### 3.4 第一次提交与推送

```powershell
git add .gitignore README.md LICENSE
git commit -m "chore: init repository with docs skeleton"
git push -u origin main
```

刷新 GitHub 页面，能看到两个文件即可。

### 3.5 分支与提交规范

```powershell
git checkout -b feat/bringup
```

- `main` 只放可工作的版本；功能在 `feat/xxx` 上做，完成再合。
- 提交信息：`feat(bsp): add uart dma rx`、`fix(board): correct hse value`、`docs: add porting steps`。
- 每天至少一次提交；**不要攒到最后一天**。

---

## 4. 第 2 天下午：接线与上电检查

### 4.1 ST-Link ↔ 板子（SWD）

| ST-Link V2 | 板子 | 说明 |
|---|---|---|
| 3.3V | 3.3V | 仅在板子不自供电时接；板子已 USB 供电则不接 |
| GND | GND | **必须共地** |
| SWDIO | PA13 / SWDIO | |
| SWCLK | PA14 / SWCLK | |
| RST | NRST | 可选；连不上时接上并“connect under reset” |

> 便宜的 ST-Link 克隆版“5V”引脚可能真是 5V，**不要**接到 3.3V。

### 4.2 USB-TTL ↔ 板子（USART1）

| USB-TTL | 板子 | 说明 |
|---|---|---|
| TX | PA10（USART1_RX） | **交叉** |
| RX | PA9（USART1_TX） | |
| GND | GND | 必须共地 |
| VCC | 不接 | 板子自己供电 |

如果板子自带 CH340 且已连到 PA9/PA10，直接插 USB 即可，不用 USB-TTL。

### 4.3 电源与 BOOT

- BOOT0 跳线接 **GND**（从 Flash 启动）；BOOT0=1 是串口下载模式。
- 上电前用万用表测 3.3V 对 GND 电阻，接近 0 Ω 说明短路，先别上电。
- 第一次上电用限流电源（200 mA）或 USB 口，观察电流是否异常。

### 4.4 CAN 接线（后面第 13 天才用，先备好）

以 SN65HVD230 为例：

| 收发器 | 板子 |
|---|---|
| VCC | 3.3V |
| GND | GND |
| TXD | PB9（CAN1_TX） |
| RXD | PB8（CAN1_RX） |
| CANH | 总线 CANH |
| CANL | 总线 CANL |

- 总线**两端各一个 120 Ω**（CANH–CANL），中间节点不接。
- TJA1050 是 5V 供电，RXD 输出 5V，虽然 F407 的 PB8 是 FT 引脚，仍建议用 3.3V 的 SN65HVD230。

### 4.5 I2C 接线（MPU6050）

| MPU6050 | 板子 |
|---|---|
| VCC | 3.3V（模块若带稳压，确认输出 3.3V） |
| GND | GND |
| SCL | PB6（I2C1_SCL） |
| SDA | PB7（I2C1_SDA） |
| AD0 | GND → 地址 0x68 |
| INT | PE0（示例，可换） |

- 模块一般自带 4.7 kΩ 上拉；没有就外接。
- 线尽量短（< 20 cm），否则 400 kHz 容易出错。

### 4.6 上电检查清单

- [ ] 3.3V 对 GND 无短路
- [ ] ST-Link 的 GND 与板子 GND 连通
- [ ] 串口 TX/RX 交叉
- [ ] BOOT0 = 0
- [ ] 板子上电后电源灯亮
- [ ] 电脑设备管理器能看到 ST-Link 和 COM 口

---

## 5. 第 3 天：CubeMX 生成板级代码

> 目的：让 CubeMX 生成时钟、引脚、HAL 配置、启动文件、链接脚本，**只生成一次**；编译用我们自己的 CMake，不用 CubeMX 的 Makefile。

### 5.1 新建工程

1. 打开 STM32CubeMX → **File → New Project**。
2. 顶部 **Part Number** 搜索你的芯片，例如 `STM32F407VET6`（或 `STM32F407IGT6`），选中 → **Start Project**。
3. 若提示下载固件包，点 Yes（或用 2.7 的手动方式）。

### 5.2 配置引脚与外设

**System Core**

| 项 | 设置 |
|---|---|
| SYS → Debug | **Serial Wire** |
| SYS → Timebase Source | **TIM7**（关键：把 SysTick 留给 FreeRTOS） |
| RCC → HSE | **Crystal/Ceramic Resonator** |

**Connectivity → USART1**

- Mode：**Asynchronous**
- Baud Rate：115200
- Word Length：8 Bits
- Parity：None
- Stop Bits：1
- Hardware Flow Control：None
- 引脚应为 PA9 / PA10

**Timers → TIM6**

- Activated：勾选
- Prescaler：83
- Counter Period：999
- auto-reload preload：Enable
- NVIC Settings → TIM6 global interrupt：**Enable**

> 84 MHz / (83+1) / (999+1) = 1 kHz。TIM6 在 APB1（42 MHz），但定时器时钟是 84 MHz（APB1 分频 >1 时 ×2）。

**GPIO**

- 找到板载 LED 引脚（示例 PF9），左键 → **GPIO_Output**
- 右键 → Enter User Label：`LED`
- GPIO output level：High（若 LED 低电平点亮，High = 灭）

**Clock Configuration**

- Input frequency：8 MHz（若板子是 25 MHz 晶振，填 25）
- PLL Source：HSE
- PLLM：8（25 MHz 时填 25）
- PLLN：336
- PLLP：2
- PLLQ：7
- SYSCLK：168 MHz
- AHB：168 MHz
- APB1：42 MHz（÷4）
- APB2：84 MHz（÷2）

点一下 “168” 让 CubeMX 自动解算，确认没有红色冲突。

### 5.3 生成代码

**Project Manager**：

- Project Name：`f407_bringup`
- Project Location：`C:\Work\cubemx`
- Toolchain/IDE：**Makefile**
- Code Generator：
  - 勾选 **Copy only the necessary library files**
  - 勾选 **Generate peripheral initialization as a pair of .c/.h files per peripheral**（可选，便于阅读）

点 **GENERATE CODE**。

### 5.4 把生成物拷进自己的工程

生成目录结构大致：

```
C:\Work\cubemx\f407_bringup\
├── Core\Inc\main.h
├── Core\Inc\stm32f4xx_hal_conf.h
├── Core\Src\main.c
├── Core\Src\system_stm32f4xx.c
├── Core\Src\stm32f4xx_hal_msp.c
├── Core\Src\stm32f4xx_it.c
├── Core\Src\stm32f4xx_hal_timebase_tim.c
├── Drivers\STM32F4xx_HAL_Driver\...
├── Drivers\CMSIS\...
├── startup_stm32f407xx.s
└── STM32F407VETX_FLASH.ld
```

在 `C:\Work\rm-framework` 下建目录并拷贝：

```powershell
cd C:\Work\rm-framework
New-Item -ItemType Directory -Force `
  third_party\stm32f4\Drivers, `
  board\f407\inc, `
  bsp\interface, bsp\stm32, `
  modules, app, cmake, tools, docs | Out-Null

# HAL + CMSIS
Copy-Item -Recurse C:\Work\cubemx\f407_bringup\Drivers\* third_party\stm32f4\Drivers\

# 板级文件
Copy-Item C:\Work\cubemx\f407_bringup\startup_stm32f407xx.s        board\f407\
Copy-Item C:\Work\cubemx\f407_bringup\STM32F407VETX_FLASH.ld        board\f407\linker.ld
Copy-Item C:\Work\cubemx\f407_bringup\Core\Src\system_stm32f4xx.c    board\f407\
Copy-Item C:\Work\cubemx\f407_bringup\Core\Src\stm32f4xx_hal_msp.c  board\f407\
Copy-Item C:\Work\cubemx\f407_bringup\Core\Src\stm32f4xx_hal_timebase_tim.c board\f407\
Copy-Item C:\Work\cubemx\f407_bringup\Core\Inc\main.h               board\f407\inc\
Copy-Item C:\Work\cubemx\f407_bringup\Core\Inc\stm32f4xx_hal_conf.h board\f407\inc\
```

**不要**拷贝 `main.c` 和 `stm32f4xx_it.c`：前者我们用 C++ 重写，后者自己写（避免和 FreeRTOS 的 SysTick 冲突）。

### 5.5 验收

打开 `board/f407/inc/stm32f4xx_hal_conf.h`，确认：

- `HSE_VALUE` 等于你的晶振频率（8000000 或 25000000）
- `HAL_CAN_MODULE_ENABLED`、`HAL_I2C_MODULE_ENABLED`、`HAL_UART_MODULE_ENABLED`、`HAL_TIM_MODULE_ENABLED` 都已定义

打开 `board/f407/linker.ld`，确认 `_estack`、`RAM`、`FLASH` 长度和芯片一致（VET6：512K Flash / 128K RAM；IGT6：1M / 192K）。

---

## 6. 第 3–4 天：CMake 工程骨架

### 6.1 目录

```
rm-framework/
├── app/                    # 业务（main.cpp 也放这里）
├── bsp/
│   ├── interface/          # 纯抽象：iuart.h / error.h ...
│   └── stm32/              # HAL 适配：hal_uart.cpp ...
├── board/
│   └── f407/
│       ├── inc/            # board.h / main.h / hal_conf.h
│       ├── board.cpp
│       ├── stm32f4xx_it.cpp
│       ├── system_stm32f4xx.c
│       ├── stm32f4xx_hal_msp.c
│       ├── stm32f4xx_hal_timebase_tim.c
│       ├── startup_stm32f407xx.s
│       └── linker.ld
├── modules/                # 设备/算法
├── third_party/
│   ├── stm32f4/            # HAL + CMSIS
│   └── freertos/           # 后面加
├── cmake/toolchain-arm-none-eabi.cmake
├── tools/
├── docs/
└── CMakeLists.txt
```

### 6.2 `cmake/toolchain-arm-none-eabi.cmake`

```cmake
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)

set(CMAKE_C_COMPILER   arm-none-eabi-gcc)
set(CMAKE_CXX_COMPILER arm-none-eabi-g++)
set(CMAKE_ASM_COMPILER arm-none-eabi-gcc)

set(CMAKE_AR      arm-none-eabi-ar)
set(CMAKE_OBJCOPY arm-none-eabi-objcopy)
set(CMAKE_OBJDUMP arm-none-eabi-objdump)
set(CMAKE_SIZE    arm-none-eabi-size)

# 交叉编译时不要尝试运行生成的可执行文件
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
```

### 6.3 根 `CMakeLists.txt`

```cmake
cmake_minimum_required(VERSION 3.20)
project(rm_framework LANGUAGES C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT BOARD)
  set(BOARD "f407" CACHE STRING "Target board: f407 | f103")
endif()

if(BOARD STREQUAL "f407")
  set(CPU_FLAGS -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard)
  set(BOARD_DIR ${CMAKE_SOURCE_DIR}/board/f407)
  set(HAL_TARGET stm32f4_hal)
elseif(BOARD STREQUAL "f103")
  set(CPU_FLAGS -mcpu=cortex-m3 -mthumb)
  set(BOARD_DIR ${CMAKE_SOURCE_DIR}/board/f103)
  set(HAL_TARGET stm32f1_hal)
else()
  message(FATAL_ERROR "Unknown BOARD=${BOARD}")
endif()

add_compile_options(${CPU_FLAGS} -ffunction-sections -fdata-sections -Wall -Wextra)
add_compile_options($<$<COMPILE_LANGUAGE:CXX>:-fno-exceptions -fno-rtti>)

add_link_options(
  ${CPU_FLAGS}
  -T${BOARD_DIR}/linker.ld
  -Wl,--gc-sections
  -Wl,-Map=${CMAKE_BINARY_DIR}/firmware.map
  -specs=nano.specs
  -specs=nosys.specs
  -u _printf_float
)

add_subdirectory(third_party)
add_subdirectory(bsp)
add_subdirectory(modules)
add_subdirectory(app)

add_executable(firmware
  ${BOARD_DIR}/startup_stm32f407xx.s
  ${BOARD_DIR}/system_stm32f4xx.c
  ${BOARD_DIR}/stm32f4xx_hal_timebase_tim.c
  ${BOARD_DIR}/stm32f4xx_hal_msp.c
  ${BOARD_DIR}/board.cpp
  ${BOARD_DIR}/stm32f4xx_it.cpp
)
target_include_directories(firmware PRIVATE ${BOARD_DIR}/inc)
target_link_libraries(firmware PRIVATE ${HAL_TARGET} bsp modules app)

add_custom_command(TARGET firmware POST_BUILD
  COMMAND ${CMAKE_OBJCOPY} -O ihex   $<TARGET_FILE:firmware> ${CMAKE_BINARY_DIR}/firmware.hex
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:firmware> ${CMAKE_BINARY_DIR}/firmware.bin
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:firmware>
)
```

> `-Wall -Wextra` 先不加 `-Werror`，等代码稳定（第 18 步）再加，避免一开始被 HAL 的警告卡住。

### 6.4 `third_party/CMakeLists.txt`

```cmake
add_subdirectory(stm32f4)
# 后面加：add_subdirectory(freertos)
```

`third_party/stm32f4/CMakeLists.txt`：

```cmake
set(HAL_SRC
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_cortex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_rcc.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_rcc_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_gpio.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_dma.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_dma_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_tim.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_tim_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_can.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_pwr.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_pwr_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_flash.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_flash_ex.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_flash_ramfunc.c
  Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_exti.c
)

add_library(stm32f4_hal STATIC ${HAL_SRC})

target_include_directories(stm32f4_hal PUBLIC
  Drivers/STM32F4xx_HAL_Driver/Inc
  Drivers/CMSIS/Device/ST/STM32F4xx/Include
  Drivers/CMSIS/Include
  ${CMAKE_SOURCE_DIR}/board/f407/inc
)

target_compile_definitions(stm32f4_hal PUBLIC
  USE_HAL_DRIVER
  STM32F407xx
)
```

### 6.5 `bsp/CMakeLists.txt`

```cmake
add_library(bsp OBJECT
  interface/error.cpp
  stm32/hal_uart.cpp
)

target_include_directories(bsp
  PUBLIC  ${CMAKE_CURRENT_SOURCE_DIR}/interface
  PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/stm32
)

# 关键：HAL 只对 bsp 自己可见，不向 modules/app 传播
target_link_libraries(bsp PRIVATE stm32f4_hal)
```

### 6.6 `modules/CMakeLists.txt` 与 `app/CMakeLists.txt`

```cmake
# modules/CMakeLists.txt
add_library(modules OBJECT modules.cpp)   # 先放一个占位文件
target_include_directories(modules PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(modules PUBLIC bsp)
```

```cmake
# app/CMakeLists.txt
add_library(app OBJECT main.cpp)
target_include_directories(app PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(app PUBLIC modules)
```

> `modules.cpp` 先写个空函数；`main.cpp` 见下一章。

### 6.7 构建

```powershell
cd C:\Work\rm-framework
cmake -S . -B build -G Ninja `
  -DCMAKE_TOOLCHAIN_FILE=cmake/toolchain-arm-none-eabi.cmake `
  -DBOARD=f407
cmake --build build
```

成功后会看到：

```
   text    data     bss     dec     hex filename
   xxxxx     xxx    xxxx   xxxxx   xxxxx build/firmware.elf
```

并生成 `build/firmware.hex` / `build/firmware.bin`。

### 6.8 烧录

**方式 A：STM32CubeProgrammer CLI（推荐）**

```powershell
& "C:\Program Files\STMicroelectronics\STM32Cube\STM32CubeProgrammer\bin\STM32_Programmer_CLI.exe" `
  -c port=SWD mode=UR `
  -w build\firmware.hex -v -rst
```

**方式 B：OpenOCD**

```powershell
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg `
  -c "program build/firmware.elf verify reset exit"
```

若提示找不到 cfg：

```powershell
openocd -s C:\Tools\xpack-openocd\share\openocd\scripts `
  -f interface/stlink.cfg -f target/stm32f4x.cfg `
  -c "program build/firmware.elf verify reset exit"
```

### 6.9 构建/烧录常见错误

| 报错 | 原因 | 解决 |
|---|---|---|
| `arm-none-eabi-gcc: not found` | PATH | 重开终端；检查 `bin` 目录 |
| `CMake Error: Could not find toolchain file` | 路径 | 用绝对路径或确认当前目录 |
| `region FLASH overflowed` | 链接脚本/优化 | 检查 `linker.ld` 容量；加 `-Os` |
| `undefined reference to _write` | 没加 nosys | 链接选项加 `-specs=nosys.specs` |
| `undefined reference to _printf_float` | 浮点打印 | 链接选项加 `-u _printf_float` |
| `No ST-Link detected` | 驱动/接线 | 换 USB 口；装 ST-Link 驱动；`mode=UR` |
| `Error: open failed` | SWD 接线/目标没电 | 查 GND/SWDIO/SWCLK；给板子上电 |
| `ninja: error: build.ninja not found` | 没配置 | 先跑 `cmake -S . -B build ...` |

---

## 7. 第 4 天：点灯 + 串口

### 7.1 `board/f407/inc/board.h`

```cpp
#pragma once

#include "stm32f4xx_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ===== 按你的原理图修改 ===== */
#define LED_Pin        GPIO_PIN_9
#define LED_GPIO_Port  GPIOF

extern UART_HandleTypeDef huart1;
extern TIM_HandleTypeDef  htim6;
extern CAN_HandleTypeDef  hcan1;
extern I2C_HandleTypeDef  hi2c1;

void board_init(void);
void Error_Handler(void);

#ifdef __cplusplus
}
#endif
```

### 7.2 `board/f407/board.cpp`

```cpp
#include "board.h"
#include "main.h"

UART_HandleTypeDef huart1;
TIM_HandleTypeDef  htim6;
CAN_HandleTypeDef  hcan1;
I2C_HandleTypeDef  hi2c1;

static void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_USART1_UART_Init(void);
static void MX_TIM6_Init(void);

extern "C" void board_init(void) {
    HAL_Init();                 // 使用 TIM7 作为 HAL 时基（CubeMX 已生成）
    SystemClock_Config();
    MX_GPIO_Init();
    MX_USART1_UART_Init();
    MX_TIM6_Init();
    HAL_TIM_Base_Start_IT(&htim6);
}

static void SystemClock_Config(void) {
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};

    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);

    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    osc.HSEState       = RCC_HSE_ON;
    osc.PLL.PLLState   = RCC_PLL_ON;
    osc.PLL.PLLSource  = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLM       = 8;      // 8 MHz / 8 = 1 MHz
    osc.PLL.PLLN       = 336;    // 1 MHz * 336 = 336 MHz
    osc.PLL.PLLP       = RCC_PLLP_DIV2;  // 168 MHz
    osc.PLL.PLLQ       = 7;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) Error_Handler();

    clk.ClockType      = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                         RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource   = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider  = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV4;
    clk.APB2CLKDivider = RCC_HCLK_DIV2;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_5) != HAL_OK) Error_Handler();
}

static void MX_GPIO_Init(void) {
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_GPIOF_CLK_ENABLE();
    gpio.Pin   = LED_Pin;
    gpio.Mode  = GPIO_MODE_OUTPUT_PP;
    gpio.Pull  = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(LED_GPIO_Port, &gpio);
    HAL_GPIO_WritePin(LED_GPIO_Port, LED_Pin, GPIO_PIN_SET); // 默认灭
}

static void MX_USART1_UART_Init(void) {
    huart1.Instance          = USART1;
    huart1.Init.BaudRate     = 115200;
    huart1.Init.WordLength   = UART_WORDLENGTH_8B;
    huart1.Init.StopBits     = UART_STOPBITS_1;
    huart1.Init.Parity       = UART_PARITY_NONE;
    huart1.Init.Mode         = UART_MODE_TX_RX;
    huart1.Init.HwFlowCtl    = UART_HWCONTROL_NONE;
    huart1.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&huart1) != HAL_OK) Error_Handler();
}

static void MX_TIM6_Init(void) {
    htim6.Instance               = TIM6;
    htim6.Init.Prescaler         = 83;
    htim6.Init.CounterMode       = TIM_COUNTERMODE_UP;
    htim6.Init.Period            = 999;
    htim6.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_ENABLE;
    if (HAL_TIM_Base_Init(&htim6) != HAL_OK) Error_Handler();
}

extern "C" void Error_Handler(void) {
    __disable_irq();
    for (;;) {}
}
```

> `MX_GPIO_Init` 只初始化了 LED；USART1 的 PA9/PA10 由 CubeMX 生成的 `HAL_UART_MspInit`（在 `stm32f4xx_hal_msp.c`）配置。TIM6 的时钟和 NVIC 同理。

### 7.3 `app/main.cpp`

```cpp
#include "board.h"
#include <cstdio>

extern "C" int _write(int, char* ptr, int len) {
    HAL_UART_Transmit(&huart1, reinterpret_cast<uint8_t*>(ptr),
                      static_cast<uint16_t>(len), 100);
    return len;
}

int main() {
    board_init();
    std::printf("hello from f407, sysclk=%lu\r\n",
                static_cast<unsigned long>(HAL_RCC_GetHCLKFreq()));

    for (;;) {
        HAL_GPIO_TogglePin(LED_GPIO_Port, LED_Pin);
        HAL_Delay(500);
        std::printf("tick %lu\r\n", static_cast<unsigned long>(HAL_GetTick()));
    }
}
```

### 7.4 `board/f407/stm32f4xx_it.cpp`

```cpp
#include "board.h"

extern "C" void USART1_IRQHandler(void) { HAL_UART_IRQHandler(&huart1); }
extern "C" void TIM6_DAC_IRQHandler(void) { HAL_TIM_IRQHandler(&htim6); }
extern "C" void CAN1_TX_IRQHandler(void)  { HAL_CAN_IRQHandler(&hcan1); }
extern "C" void CAN1_RX0_IRQHandler(void) { HAL_CAN_IRQHandler(&hcan1); }
extern "C" void CAN1_RX1_IRQHandler(void) { HAL_CAN_IRQHandler(&hcan1); }
extern "C" void CAN1_SCE_IRQHandler(void) { HAL_CAN_IRQHandler(&hcan1); }
extern "C" void I2C1_EV_IRQHandler(void)  { HAL_I2C_EV_IRQHandler(&hi2c1); }
extern "C" void I2C1_ER_IRQHandler(void)  { HAL_I2C_ER_IRQHandler(&hi2c1); }
```

> **不要**在这里定义 `SysTick_Handler`、`SVC_Handler`、`PendSV_Handler`：接 FreeRTOS 后由 `FreeRTOSConfig.h` 的宏映射，重复定义会链接冲突。
> `TIM7_IRQHandler` 由 CubeMX 生成的 `stm32f4xx_hal_timebase_tim.c` 提供，也不要重复定义。

### 7.5 验证

1. 编译、烧录。
2. 打开串口工具（VS Code Serial Monitor 或 `python -m serial.tools.miniterm COM5 115200`）。
3. 应看到：

```
hello from f407, sysclk=168000000
tick 500
tick 1000
...
```

4. LED 以 1 Hz 闪烁。

若串口乱码：先查波特率、GND、`HSE_VALUE` 是否等于实际晶振。

### 7.6 打 tag

```powershell
git add .
git commit -m "feat(board): f407 clock, gpio, uart1 bringup"
git tag v0.1-bringup
git push origin feat/bringup --tags
```

---

## 8. 第 5–6 天：Error / Result 与 UART 接口

### 8.1 `bsp/interface/error.h`

```cpp
#pragma once
#include <cstdint>

namespace fw {

enum class Error : std::uint16_t {
    Ok = 0,
    NotInitialized,
    InvalidArg,
    Busy,
    Timeout,
    Hardware,
    Checksum,
    Overflow,
    NotSupported,
    Offline,
    Unknown,
};

constexpr const char* to_string(Error e) {
    switch (e) {
        case Error::Ok:             return "Ok";
        case Error::NotInitialized: return "NotInitialized";
        case Error::InvalidArg:     return "InvalidArg";
        case Error::Busy:           return "Busy";
        case Error::Timeout:        return "Timeout";
        case Error::Hardware:       return "Hardware";
        case Error::Checksum:       return "Checksum";
        case Error::Overflow:       return "Overflow";
        case Error::NotSupported:   return "NotSupported";
        case Error::Offline:        return "Offline";
        default:                    return "Unknown";
    }
}

} // namespace fw
```

### 8.2 `bsp/interface/result.h`

```cpp
#pragma once
#include "error.h"

namespace fw {

template <typename T>
class Result {
public:
    Result(T value) : value_(value), error_(Error::Ok) {}
    Result(Error e) : value_{}, error_(e) {}

    bool ok() const { return error_ == Error::Ok; }
    Error error() const { return error_; }
    T& value() { return value_; }
    const T& value() const { return value_; }

private:
    T value_{};
    Error error_;
};

} // namespace fw
```

### 8.3 `bsp/interface/span.h`

```cpp
#pragma once
#include <cstddef>
#include <cstdint>

namespace fw {

class ByteSpan {
public:
    constexpr ByteSpan() = default;
    constexpr ByteSpan(std::uint8_t* data, std::size_t size) : data_(data), size_(size) {}

    template <std::size_t N>
    constexpr ByteSpan(std::uint8_t (&arr)[N]) : data_(arr), size_(N) {}

    std::uint8_t* data() const { return data_; }
    std::size_t size() const { return size_; }
    std::uint8_t& operator[](std::size_t i) const { return data_[i]; }

private:
    std::uint8_t* data_{nullptr};
    std::size_t size_{0};
};

} // namespace fw
```

### 8.4 `bsp/interface/iuart.h`

```cpp
#pragma once
#include "error.h"
#include "span.h"
#include <cstdint>

namespace fw {

enum class UartId : std::uint8_t { Uart1, Uart2, Uart3, Uart4, Uart5, Uart6 };

struct UartConfig {
    UartId id{UartId::Uart1};
    std::uint32_t baud{115200};
};

class IUart {
public:
    using RxCallback = void (*)(void* ctx, ByteSpan data);

    virtual ~IUart() = default;

    virtual Error init(const UartConfig& cfg) = 0;
    virtual Error write(ByteSpan data, std::uint32_t timeout_ms) = 0; // 阻塞
    virtual Error writeAsync(ByteSpan data) = 0;                      // IT/DMA
    virtual Error read(ByteSpan out, std::uint32_t timeout_ms) = 0;   // 阻塞
    virtual Error startRx() = 0;                                      // 开启接收
    virtual void setRxCallback(RxCallback cb, void* ctx) = 0;
};

} // namespace fw
```

### 8.5 `bsp/stm32/hal_uart.cpp`（先只做阻塞）

```cpp
#include "iuart.h"
#include "board.h"

namespace fw {

class HalUart final : public IUart {
public:
    Error init(const UartConfig& cfg) override {
        handle_ = (cfg.id == UartId::Uart1) ? &huart1 : nullptr;
        if (!handle_) return Error::NotSupported;
        return Error::Ok;
    }

    Error write(ByteSpan data, std::uint32_t timeout_ms) override {
        if (!handle_) return Error::NotInitialized;
        auto st = HAL_UART_Transmit(handle_, data.data(),
                                    static_cast<uint16_t>(data.size()), timeout_ms);
        if (st == HAL_OK)    return Error::Ok;
        if (st == HAL_TIMEOUT) return Error::Timeout;
        return Error::Hardware;
    }

    Error writeAsync(ByteSpan) override { return Error::NotSupported; }
    Error read(ByteSpan, std::uint32_t) override { return Error::NotSupported; }
    Error startRx() override { return Error::NotSupported; }
    void setRxCallback(RxCallback, void*) override {}

private:
    UART_HandleTypeDef* handle_{nullptr};
};

} // namespace fw
```

### 8.6 回环测试

1. 用杜邦线把 PA9 和 PA10 短接（如果板载 CH340 已接，先拔掉相关跳线帽）。
2. 在 `main` 里初始化 `HalUart`，写 `"abc"`、读 3 字节，比较。
3. 再用“不接 RX”的场景验证返回 `Error::Timeout`（`HAL_UART_Receive` 超时）。

### 8.7 验收

- [ ] 发送/接收一致
- [ ] 超时返回 `Error::Timeout`，不卡死
- [ ] 未初始化调用返回 `Error::NotInitialized`

---

## 9. 第 7–8 天：UART 中断与 DMA

### 9.1 环形缓冲（SPSC）

```cpp
class RingBuffer {
public:
    bool push(std::uint8_t b) {
        auto next = static_cast<std::uint16_t>((head_ + 1) & kMask);
        if (next == tail_) return false;      // 满
        buf_[head_] = b;
        head_ = next;
        return true;
    }

    std::size_t pop(std::uint8_t* out, std::size_t n) {
        std::size_t cnt = 0;
        while (cnt < n && tail_ != head_) {
            out[cnt++] = buf_[tail_];
            tail_ = static_cast<std::uint16_t>((tail_ + 1) & kMask);
        }
        return cnt;
    }

private:
    static constexpr std::uint16_t kSize = 1024;
    static constexpr std::uint16_t kMask = kSize - 1;
    volatile std::uint16_t head_{0};
    volatile std::uint16_t tail_{0};
    std::uint8_t buf_[kSize]{};
};
```

> 单生产者（ISR）单消费者（任务）时，`head_` 只由 ISR 写、`tail_` 只由任务写，天然无锁；不要把 `push` 放到任务里。

### 9.2 中断接收

在 `HalUart::startRx()` 里：

```cpp
handle_->Instance->CR1 |= USART_CR1_RXNEIE;
HAL_NVIC_SetPriority(USART1_IRQn, 6, 0);   // 数值 >= configMAX_SYSCALL_INTERRUPT_PRIORITY
HAL_NVIC_EnableIRQ(USART1_IRQn);
```

ISR 里不要做解析，直接读 `DR` 更轻；但**不要**再调 `HAL_UART_IRQHandler`（它会重复读 DR）：

```cpp
extern "C" void USART1_IRQHandler(void) {
    if (USART1->SR & USART_SR_RXNE) {
        std::uint8_t b = static_cast<std::uint8_t>(USART1->DR);
        g_uart1_rx.push(b);                 // 只搬运
        BaseType_t woken = pdFALSE;
        vTaskNotifyGiveFromISR(g_uart1_task, &woken);
        portYIELD_FROM_ISR(woken);
    }
    if (USART1->SR & USART_SR_ORE) {
        (void)USART1->DR;                   // 读 SR 再读 DR 清 ORE
    }
}
```

> 两条路二选一：要么用 HAL 的 `HAL_UART_Receive_IT` + `HAL_UART_RxCpltCallback`（省事，开销略大）；要么像上面直接操作寄存器（轻，但要自己处理错误标志）。不要混用。

### 9.3 DMA 发送

```cpp
Error HalUart::writeAsync(ByteSpan data) {
    if (!handle_) return Error::NotInitialized;
    if (tx_busy_) return Error::Busy;
    tx_busy_ = true;
    if (HAL_UART_Transmit_DMA(handle_, data.data(),
                              static_cast<uint16_t>(data.size())) != HAL_OK) {
        tx_busy_ = false;
        return Error::Hardware;
    }
    return Error::Ok;
}

extern "C" void HAL_UART_TxCpltCallback(UART_HandleTypeDef* huart) {
    if (huart == &huart1) { g_uart1.txComplete(); }
}
```

### 9.4 DMA 接收 + IDLE

```cpp
// 启动：DMA circular + IDLE 中断
HAL_UARTEx_ReceiveToIdle_DMA(&huart1, buf, sizeof(buf));
__HAL_DMA_DISABLE_IT(huart1.hdmarx, DMA_IT_HT);   // 不需要半传输可关

// 回调：一次 IDLE 或半满/全满都会进来
extern "C" void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef* huart, uint16_t size) {
    if (huart == &huart1) {
        g_uart1.onRx(reinterpret_cast<const std::uint8_t*>(huart->pRxBuffPtr), size);
    }
}
```

### 9.5 测试脚本（Python）

```python
import serial, time

ser = serial.Serial("COM5", 115200, timeout=0.1)
ser.write(b"ping\n")
time.sleep(0.2)
print(ser.read(256))
ser.close()
```

压力测试：每 1 ms 发 100 字节，连续 10 分钟，统计回显丢失。

### 9.6 三种模式对比（写进文档）

| 模式 | CPU 占用 | 吞吐 | 实现复杂度 | 适用 |
|---|---|---|---|---|
| 阻塞 | 高（忙等/睡眠） | 低 | 低 | 初始化、短命令 |
| 中断 | 中 | 中 | 中 | 命令帧、低频传感器 |
| DMA | 低 | 高 | 高 | 1 kHz 遥测、日志、IMU |

---

## 10. 第 9 天：日志

- `LOG_INFO("imu", "bias=%.3f", b)`：编译期 level + 模块 tag + DWT 时间戳。
- 生产者只做 `snprintf` 到栈缓冲 → 入队；logger 任务取出 → UART DMA。
- ISR 里**禁止**格式化；最多置一个标志/入队。
- 同一条日志 1 s 内限流 N 次。
- 验收：3 个任务同时打印不串行；关闭日志后 `.text` 明显变小。

---

## 11. 第 10 天：DWT + TIM6

```cpp
// DWT 初始化
CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
DWT->CYCCNT = 0;
DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;

static inline std::uint32_t dwt_cycles() { return DWT->CYCCNT; }
static inline std::uint32_t dwt_us() { return dwt_cycles() / (SystemCoreClock / 1000000U); }
```

- TIM6 中断里只 `g_tick6++` 并 `vTaskNotifyGiveFromISR`（接 RTOS 后）。
- 用 GPIO 翻转 + 示波器测 1 kHz；用 DWT 统计相邻两次唤醒间隔，输出 max/avg/σ。

---

## 12. 第 11–12 天：FreeRTOS

### 12.1 获取源码

```powershell
cd C:\Work\rm-framework\third_party
git clone --depth 1 https://github.com/FreeRTOS/FreeRTOS-Kernel.git freertos
```

只用：

- `FreeRTOS-Kernel/include`
- `FreeRTOS-Kernel/portable/GCC/ARM_CM4F`
- `FreeRTOS-Kernel/portable/MemMang/heap_4.c`

### 12.2 `FreeRTOSConfig.h` 关键项

```c
#define configUSE_PREEMPTION                    1
#define configUSE_PORT_OPTIMISED_TASK_SELECTION 1
#define configCPU_CLOCK_HZ                      168000000
#define configTICK_RATE_HZ                      1000
#define configMAX_PRIORITIES                    8
#define configMINIMAL_STACK_SIZE                128
#define configTOTAL_HEAP_SIZE                   (32 * 1024)
#define configMAX_TASK_NAME_LEN                 16
#define configUSE_16_BIT_TICKS                  0
#define configUSE_MUTEXES                       1
#define configUSE_RECURSIVE_MUTEXES             1
#define configUSE_COUNTING_SEMAPHORES           1
#define configCHECK_FOR_STACK_OVERFLOW          2
#define configUSE_MALLOC_FAILED_HOOK            1
#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5
#define configPRIO_BITS                         4

/* 关键：把 FreeRTOS 的异常处理映射到 CMSIS 向量名 */
#define vPortSVCHandler     SVC_Handler
#define xPortPendSVHandler  PendSV_Handler
#define xPortSysTickHandler SysTick_Handler

#define configASSERT(x) \
    if ((x) == 0) { taskDISABLE_INTERRUPTS(); for (;;) {} }
```

> 因为 CubeMX 已把 HAL 时基设为 TIM7，SysTick 可以完全交给 FreeRTOS；不要再自己定义 `SysTick_Handler`。

### 12.3 启动顺序

```cpp
int main() {
    board_init();          // HAL + 时钟 + 外设
    bsp_init();            // 外设实例
    modules_init();
    app_init();            // 创建任务/队列
    vTaskStartScheduler(); // 不再返回
    for (;;) {}
}
```

### 12.4 任务表（先空跑）

| 任务 | 优先级 | 周期 | 栈（字） | 说明 |
|---|---|---|---|---|
| `task_imu` | 6 | 1 ms | 256 | 通知触发 |
| `task_control` | 5 | 1 ms | 512 | 队列收指令 |
| `task_comm` | 4 | 事件 | 512 | 流缓冲 |
| `task_safety` | 4 | 10 ms | 256 | 事件组 |
| `task_telemetry` | 2 | 10 ms | 384 | 队列 |
| `task_logger` | 1 | 事件 | 256 | 环形缓冲 |

验收：`vTaskList()` 能看到全部任务；`uxTaskGetStackHighWaterMark` 记录；跑 1 小时不死机。

---

## 13. 第 13–14 天：CAN

### 13.1 CubeMX 配置

- Connectivity → CAN1 → Activated
- Bit Timings：Prescaler 6，Time Quanta in Bit Segment 1 = 11，Segment 2 = 2，SJW = 1 → 500 kbps（42 MHz APB1）
- NVIC：CAN1 RX0 / TX / SCE 中断使能
- 引脚：PB8/PB9（AF9）

### 13.2 过滤器与启动

```cpp
CAN_FilterTypeDef f{};
f.FilterBank = 0;
f.FilterMode = CAN_FILTERMODE_IDMASK;
f.FilterScale = CAN_FILTERSCALE_32BIT;
f.FilterIdHigh = 0x0000;
f.FilterIdLow = 0x0000;
f.FilterMaskIdHigh = 0x0000;   // 全通过
f.FilterMaskIdLow = 0x0000;
f.FilterFIFOAssignment = CAN_RX_FIFO0;
f.FilterActivation = ENABLE;
HAL_CAN_ConfigFilter(&hcan1, &f);
HAL_CAN_Start(&hcan1);
HAL_CAN_ActivateNotification(&hcan1, CAN_IT_RX_FIFO0_MSG_PENDING |
                                      CAN_IT_ERROR | CAN_IT_BUSOFF);
```

### 13.3 收发

```cpp
CAN_TxHeaderTypeDef tx{};
tx.StdId = 0x201;
tx.IDE = CAN_ID_STD;
tx.RTR = CAN_RTR_DATA;
tx.DLC = 8;
uint32_t mailbox;
HAL_CAN_AddTxMessage(&hcan1, &tx, data, &mailbox);

// RX 回调
extern "C" void HAL_CAN_RxFifo0MsgPendingCallback(CAN_HandleTypeDef* h) {
    CAN_RxHeaderTypeDef rx;
    uint8_t data[8];
    HAL_CAN_GetRxMessage(h, CAN_RX_FIFO0, &rx, data);
    // 入队，不在 ISR 解析
}
```

### 13.4 bus-off 恢复

```cpp
extern "C" void HAL_CAN_ErrorCallback(CAN_HandleTypeDef* h) {
    if (h->ErrorCode & HAL_CAN_ERROR_BOF) {
        HAL_CAN_Stop(h);
        HAL_CAN_Start(h);   // 简化处理；必要时重新配置滤波器
    }
}
```

验收：双板 500 kbps 互发 1 万帧不丢；拔掉一端后恢复；USB-CAN 抓包正确。

---

## 14. 第 15–16 天：I2C + MPU6050

### 14.1 CubeMX 配置

- Connectivity → I2C1 → I2C，Speed Mode Fast Mode，400 kHz
- 引脚 PB6/PB7
- NVIC：I2C1 event/error 中断（用 DMA 时也要开）

### 14.2 读 WHO_AM_I

```cpp
uint8_t who = 0;
HAL_I2C_Mem_Read(&hi2c1, 0x68 << 1, 0x75, I2C_MEMADD_SIZE_8BIT, &who, 1, 100);
// who == 0x68
```

### 14.3 初始化序列

| 寄存器 | 值 | 作用 |
|---|---|---|
| 0x6B PWR_MGMT_1 | 0x01 | 唤醒，时钟源取陀螺 X |
| 0x19 SMPLRT_DIV | 0x00 | 1 kHz 采样（DLPF 开启时） |
| 0x1A CONFIG | 0x03 | DLPF 42 Hz |
| 0x1B GYRO_CONFIG | 0x08 | ±500 dps |
| 0x1C ACCEL_CONFIG | 0x08 | ±4 g |
| 0x37 INT_PIN_CFG | 0x10 | INT 低电平有效 |
| 0x38 INT_ENABLE | 0x01 | 数据就绪中断 |

读 14 字节：从 `0x3B` 开始，前 6 字节加速度、2 字节温度、6 字节陀螺。

### 14.4 校准与姿态

```cpp
// 静止 2 s，采集 2000 组，求均值
bias_gx = sum_gx / n;  // 同理 gy/gz
```

互补滤波（1 kHz）：

```cpp
pitch_acc = atan2f(-ax, sqrtf(ay*ay + az*az)) * 57.29578f;
pitch = 0.98f * (pitch + gy * dt) + 0.02f * pitch_acc;
```

验收：静态 10 分钟漂移 < 1°；转动 90° 跟踪无明显滞后。

---

## 15. 第 17–18 天：模块封装与系统任务

- 按 BOM 做 2–3 个模块：电机（CAN）、遥控器（DBUS/SBUS）、舵机（PWM）。
- 统一接口：

```cpp
class IModule {
public:
    virtual ~IModule() = default;
    virtual Error init() = 0;
    virtual Error update() = 0;
    virtual bool online() const = 0;
};
```

- 每个模块一个 `test_xxx.cpp` 入口，能脱离业务单独跑。
- 控制任务 1 kHz：TIM6 通知 → 读 IMU → 计算 → 输出。
- 抖动测量：DWT 记录相邻唤醒间隔，输出 `max/avg/σ`。
- 验收：抖动 < ±50 µs，CPU < 60%。

---

## 16. 第 19–20 天：故障注入

逐项做，记录到 `docs/05-test-report.md`：

| 注入 | 期望返回 | 期望动作 |
|---|---|---|
| 拔掉 CAN 线 | `Error::Offline` | 电机离线，降额/停机 |
| I2C 从机不应答 | `Error::Timeout` | 重试 3 次后标记 IMU 故障 |
| 串口 CRC 错 | `Error::Checksum` | 丢帧计数，连续 N 次离线 |
| 参数越界 | `Error::InvalidArg` | 拒绝并回 NAK |
| 栈溢出 | hook 记录任务名 | 安全停机 |
| 看门狗 | IWDG 复位 | 记录复位原因 |

验收：没有 `while(1)` 死等；没有“返回 void 但失败”的接口。

---

## 17. 第 21–22 天：移植 F103

1. CubeMX 新建 F103C8T6 工程：72 MHz、USART1（PA9/PA10）、TIM3 1 kHz、SWD。
2. 生成并拷贝到 `board/f103/`、`third_party/stm32f1/`。
3. CMake 增加 `BOARD=f103` 分支：

```cmake
elseif(BOARD STREQUAL "f103")
  set(CPU_FLAGS -mcpu=cortex-m3 -mthumb)
  set(BOARD_DIR ${CMAKE_SOURCE_DIR}/board/f103)
  set(HAL_TARGET stm32f1_hal)
```

4. 只实现 `HalUart` + `HalTimer`。
5. 构建：

```powershell
cmake -S . -B build-f103 -G Ninja `
  -DCMAKE_TOOLCHAIN_FILE=cmake/toolchain-arm-none-eabi.cmake `
  -DBOARD=f103
cmake --build build-f103
```

验收：串口打印 + 1 kHz 翻转 LED + 日志；**app/modules 零修改**；记录 diff 与资源对比。

---

## 18. 第 23–25 天：文档、视频、发布

### 18.1 文档

```
docs/
├── 01-architecture.md
├── 02-directory.md
├── 03-interface.md
├── 04-porting.md
├── 05-test-report.md
└── 06-hardware.md
```

### 18.2 视频分镜（5 分钟）

| 时间 | 内容 |
|---|---|
| 0:00–0:20 | 硬件全景、任务目标 |
| 0:20–0:50 | 架构图/目录 |
| 0:50–2:00 | UART 三模式、CAN、I2C 演示 |
| 2:00–2:50 | 1 kHz 抖动、CPU/栈数据 |
| 2:50–3:40 | 故障注入（拔线、超时、限位） |
| 3:40–4:30 | F103 移植演示 |
| 4:30–5:00 | 总结与不足 |

### 18.3 发布

```powershell
git checkout main
git merge feat/bringup
git tag v1.0
git push origin main --tags
```

在干净目录 clone 一次，按 README 从零编译，确认能复现。

---

## 19. FAQ（按报错查）

| 报错/现象 | 排查顺序 |
|---|---|
| `arm-none-eabi-gcc: not found` | PATH → 重开终端 → `where.exe arm-none-eabi-gcc` |
| 串口乱码 | 波特率 → GND → `HSE_VALUE` → 时钟树 |
| 串口无输出 | TX/RX 是否交叉 → 是否板载 CH340 占用 → `_write` 是否被链接 |
| 烧录找不到芯片 | 板子供电 → SWDIO/SWCLK → `mode=UR` → 换 ST-Link |
| `region RAM overflowed` | 增大栈/堆 → 减全局数组 → 查 `linker.ld` |
| HardFault | 栈溢出 → 空指针 → 未对齐访问 → 中断里用了浮点/阻塞 |
| `HAL_Delay` 卡死 | TIM7 时基没启动 → 中断优先级 → `HAL_InitTick` |
| FreeRTOS 进 `configASSERT` | 中断优先级 ≥ 5 → 堆不够 → 在中断里调了非 FromISR API |
| `SysTick_Handler` 重复定义 | 删掉自己写的；用 `#define xPortSysTickHandler SysTick_Handler` |
| `xTaskCreate` 返回失败 | `configTOTAL_HEAP_SIZE` 太小 → 改静态创建 |
| CAN 发不出去 | 终端电阻 → 波特率 → 是否 `HAL_CAN_Start` → 邮箱是否满 |
| I2C 卡死 | 上拉 → 地址（0x68<<1）→ 总线恢复 → 降低到 100 kHz |

---

## 20. 25 天计划表

| 天 | 内容 | 产出 |
|---|---|---|
| D1 | Git + VS Code | `git --version`，SSH 通 |
| D2 | ARM GCC / CMake / Ninja / OpenOCD / CubeMX | `check_env.ps1` 全绿 |
| D3 | 参考代码 + 建仓库 + 接线 | 首次 push，接线表 |
| D4 | CubeMX 生成 + 拷入工程 | `board/f407/` 齐全 |
| D5 | CMake 骨架 + 编译 | `firmware.elf` |
| D6 | 点灯 + 串口 | 串口输出 `hello` |
| D7 | Error/Result/ByteSpan | 单测通过 |
| D8 | UART 阻塞 + 回环 | 回环/超时测试 |
| D9 | UART 中断 | 不定长帧不丢 |
| D10 | UART DMA | 1 kHz 压力测试 |
| D11 | 日志 | 多任务不串行 |
| D12 | DWT + TIM6 | 1 kHz 方波 |
| D13 | FreeRTOS 接入 | 6 个任务空跑 |
| D14 | 任务通信/栈水位 | 任务表 + 数据 |
| D15 | CAN 收发 | 双板 1 万帧 |
| D16 | CAN 错误恢复 | bus-off 恢复 |
| D17 | I2C 阻塞/DMA | WHO_AM_I |
| D18 | MPU6050 + 姿态 | 静态漂移 < 1° |
| D19 | 模块封装 | 单模块测试 |
| D20 | 系统任务/抖动 | 抖动 < ±50 µs |
| D21 | 故障注入 | 故障表 |
| D22 | 性能/CI | 报告 + badge |
| D23 | F103 移植 | 第二块板跑通 |
| D24 | 文档 | 6 篇文档 |
| D25 | 视频 + 发布 | tag v1.0 |

> 这是“全职、顺利”的节奏；遇到下载慢、器件坏、调试卡住，按 1.5 倍时间预留。
