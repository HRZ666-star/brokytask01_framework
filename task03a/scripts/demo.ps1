# 切换演示配置：把 task03a\demo\<Mode>.json 复制成控制器启动时读取的 task03a\data\tune.json。
# 用法：
#   .\demo.ps1 -Mode step    # ① 阶跃响应（PD，无扰动）
#   .\demo.ps1 -Mode kick    # ② 受扰恢复（PD + t=3 s 推力脉冲 4 N × 0.1 s）
#   .\demo.ps1 -Mode lqr     # ③ LQR 阶跃
#   .\demo.ps1 -Mode off     # 恢复默认参数（删除 tune.json）
#
# 切换后需要在 Webots 里 Reload World（Ctrl+Shift+R），控制器才会重新读取参数。

param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('step', 'kick', 'lqr', 'off')]
    [string]$Mode
)

$ErrorActionPreference = 'Stop'
$task = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)   # task03a
$demo = Join-Path $task 'demo'
$tune = Join-Path $task 'data\tune.json'

if ($Mode -eq 'off') {
    Remove-Item -LiteralPath $tune -ErrorAction SilentlyContinue
    Write-Host "[demo] 已删除 tune.json，控制器使用代码里的默认参数（PD）"
    return
}

$src = Join-Path $demo "$Mode.json"
if (-not (Test-Path $src)) { throw "找不到预设文件 $src" }

if (-not (Test-Path (Split-Path -Parent $tune))) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $tune) | Out-Null
}
Copy-Item -LiteralPath $src -Destination $tune -Force
Write-Host "[demo] 已应用 $Mode 预设 -> $tune"
Write-Host "[demo] 参数：$(Get-Content -LiteralPath $tune -Raw -Encoding UTF8)"
Write-Host "[demo] 到 Webots 里按 Ctrl+Shift+R（Reload World）后点播放"

