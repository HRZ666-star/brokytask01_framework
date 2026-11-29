# 无头跑一次 cart_pole.wbt，用法：
#   .\run_sim.ps1 -Tune '{"algo":"pd","kx":0.2}' -Port 1330
# 会写 task03a\data\tune.json，跑完后打印 [cfg]/[done] 行与 csv 位置。

param(
    [string]$Tune = '{}',
    [int]$Port = 1330,
    [int]$TimeoutSec = 120,
    [string]$World = 'task03a/worlds/cart_pole.wbt'
)

$ErrorActionPreference = 'Stop'
$task = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)   # task03a
$proj = Split-Path -Parent $task                                                # repo root
$data = Join-Path $task 'data'
# 找 Webots：优先环境变量 WEBOTS，其次常见安装位置
function Resolve-Webots {
    if ($env:WEBOTS) {
        if (Test-Path $env:WEBOTS) { return $env:WEBOTS }
        throw "环境变量 WEBOTS 指向的路径不存在: $env:WEBOTS"
    }
    $candidates = @('C:/Program Files/Webots/msys64/mingw64/bin/webots.exe')
    foreach ($drive in @('C:', 'D:', 'E:')) {
        # 不存在的盘符会让 Get-ChildItem 绑定失败，先探一下
        if (-not (Test-Path ($drive + '/'))) { continue }
        $candidates += Get-ChildItem -Path ($drive + '/') -Directory -Filter 'Webots*' -ErrorAction SilentlyContinue |
            ForEach-Object { Join-Path $_.FullName 'msys64/mingw64/bin/webots.exe' }
    }
    foreach ($c in $candidates) { if ($c -and (Test-Path $c)) { return $c } }
    throw "找不到 webots.exe。请设置环境变量后重试，例如: `$env:WEBOTS = 'C:/Program Files/Webots/msys64/mingw64/bin/webots.exe'"
}

$webots = Resolve-Webots

if (-not (Test-Path $data)) { New-Item -ItemType Directory -Path $data | Out-Null }
if ($Tune -ne '{}') { $Tune | Set-Content (Join-Path $data 'tune.json') -Encoding UTF8 }
else { Remove-Item (Join-Path $data 'tune.json') -ErrorAction SilentlyContinue }

$logOut = Join-Path $data 'webots_stdout.txt'
Remove-Item -LiteralPath $logOut -ErrorAction SilentlyContinue

$job = Start-Job -ScriptBlock {
    param($exe, $proj, $port, $out, $world)
    Set-Location $proj
    & $exe --batch --mode=fast --no-rendering --stdout --stderr --port=$port `
        $world 2>&1 | Out-File -FilePath $out -Encoding UTF8
} -ArgumentList $webots, $proj, $Port, $logOut, $World

# 轮询：看到 [done] 或控制器退出就收工，不必等满超时
$sw = [Diagnostics.Stopwatch]::StartNew()
while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
    Start-Sleep -Milliseconds 400
    if (Test-Path $logOut) {
        $txt = Get-Content $logOut -Raw -ErrorAction SilentlyContinue
        if ($txt -and $txt -match '\[done\]') { break }
    }
    if ($job.State -ne 'Running') { break }
}
if ($sw.Elapsed.TotalSeconds -ge $TimeoutSec) { Write-Host "[warn] timeout ${TimeoutSec}s" -ForegroundColor Yellow }
Receive-Job $job | Out-Null
Remove-Job $job -Force
Get-Process webots* -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

if (Test-Path $logOut) {
    Get-Content $logOut | Select-String -Pattern '\[cfg\]|\[tune\]|\[done\]|\[lqr\]|rror' |
        ForEach-Object { $_.Line }
    $csv = Join-Path $data 'sim.csv'
    if (Test-Path $csv) {
        $n = (Get-Content $csv | Measure-Object -Line).Lines
        Write-Host "[csv] $csv  lines=$n" -ForegroundColor Cyan
    }
}
