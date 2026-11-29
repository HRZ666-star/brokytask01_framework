param(
    [string]$PortName = "COM7",
    [int]$BaudRate = 115200
)

$ErrorActionPreference = "Stop"

function Get-Crc8([byte[]]$data) {
    [int]$crc = 0
    foreach ($b in $data) {
        $crc = $crc -bxor $b
        for ($i = 0; $i -lt 8; $i++) {
            if ($crc -band 0x80) {
                $crc = (($crc -shl 1) -bxor 0x07) -band 0xFF
            } else {
                $crc = ($crc -shl 1) -band 0xFF
            }
        }
    }
    return [byte]$crc
}

function New-Frame([int]$value, [byte]$forceCrc = 0xFF) {
    $payload = [BitConverter]::GetBytes([int32]$value)
    [Array]::Reverse($payload)

    $body = [byte[]]@(0x04, 0x01) + $payload
    $crc = if ($forceCrc -ne 0xFF) { $forceCrc } else { Get-Crc8 $body }

    $frame = [byte[]]@(0xAA, 0x55) + $body + [byte[]]@($crc)
    return $frame
}

function Send-Frame([string]$label, [byte[]]$frame) {
    $hex = ($frame | ForEach-Object { $_.ToString("X2") }) -join " "
    Write-Host ""
    Write-Host "TX $label" -ForegroundColor Cyan
    Write-Host "   $hex" -ForegroundColor DarkGray
    $serial.Write($frame, 0, $frame.Length)
}

function Read-For([int]$milliseconds) {
    $deadline = (Get-Date).AddMilliseconds($milliseconds)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 80
        $chunk = $serial.ReadExisting()
        if ($chunk) {
            Write-Host $chunk -NoNewline
        }
    }
}

$serial = New-Object System.IO.Ports.SerialPort
$serial.PortName = $PortName
$serial.BaudRate = $BaudRate
$serial.Parity = [System.IO.Ports.Parity]::None
$serial.DataBits = 8
$serial.StopBits = [System.IO.Ports.StopBits]::One
$serial.ReadTimeout = 200
$serial.WriteTimeout = 500

Write-Host "打开 $PortName @ $BaudRate ..." -ForegroundColor Yellow
$serial.Open()
Start-Sleep -Milliseconds 400
$serial.DiscardInBuffer()

Write-Host ""
Write-Host "=== 1. 合法帧：目标 +10000 mdeg（+10 度）===" -ForegroundColor Green
Send-Frame "valid +10000" (New-Frame 10000)
Read-For 250

Write-Host ""
Write-Host "=== 2. 坏 CRC：目标仍写 +10000，但 CRC 故意改成 00 ===" -ForegroundColor Red
Send-Frame "bad crc, target +10000" (New-Frame 10000 0x00)
Read-For 500

$serial.Close()
Write-Host ""
Write-Host "发送结束。" -ForegroundColor Yellow
