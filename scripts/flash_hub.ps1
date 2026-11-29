# Writes the Wi-Fi of THIS place into secrets.h, builds the hub firmware and flashes it over USB.
. "$PSScriptRoot\common.ps1"
$hubDir  = Join-Path $Root 'firmware\hub'
$secrets = Join-Path $hubDir 'include\secrets.h'
if (-not (Test-Path $secrets)) { Write-Host "Thieu firmware\hub\include\secrets.h (giai nen file PRIVATE)." -ForegroundColor Red; exit 1 }

$ssid = Read-Host "Ten Wi-Fi (phai la Wi-Fi 2.4 GHz, cung mang voi may tinh chay gateway)"
$sec  = Read-Host "Mat khau Wi-Fi" -AsSecureString
$pass = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
if (-not $ssid) { Write-Host "Chua nhap ten Wi-Fi."; exit 1 }

$lines = Get-Content $secrets | ForEach-Object {
    if ($_ -match '^\s*#define\s+WIFI_SSID\s')     { '#define WIFI_SSID      "' + ($ssid -replace '"', '\"') + '"' }
    elseif ($_ -match '^\s*#define\s+WIFI_PASSWORD\s') { '#define WIFI_PASSWORD  "' + ($pass -replace '"', '\"') + '"' }
    else { $_ }
}
Set-Content -Path $secrets -Value $lines -Encoding ascii
Write-Host "Da cap nhat secrets.h"

# USB port of the YoloUNO (native USB, VID 303A PID 1001)
$port = $null
$dev = Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -like 'USB\VID_303A&PID_1001*' -and $_.Name -match '\((COM\d+)\)' } | Select-Object -First 1
if ($dev) { [void]($dev.Name -match '\((COM\d+)\)'); $port = $Matches[1] }
if (-not $port) { $port = Read-Host "Khong tu tim thay cong USB. Nhap cong COM cua hub (vi du COM5)" }
Write-Host "Cong USB cua hub: $port"

$fwDir = Join-Path $Root 'firmware'
$fwPy = Join-Path $fwDir '.venv\Scripts\python.exe'
if (-not (Test-Path $fwPy)) { & (Get-Python) -m venv (Join-Path $fwDir '.venv') }
if (-not (Test-Path (Join-Path $fwDir '.venv\Scripts\pio.exe'))) {
    Write-Host "Cai PlatformIO (lan dau, can Internet, mat vai phut) ..."
    & $fwPy -m pip install --quiet platformio
}
$pio = Join-Path $fwDir '.venv\Scripts\pio.exe'
Set-Location $hubDir
& $pio run -e hub -j 3 -t upload --upload-port $port
if ($LASTEXITCODE -ne 0) {
    Write-Host "Nap that bai. Thu: giu nut BOOT, bam RESET, tha BOOT roi chay lai; dong moi serial monitor; rut cam lai cap USB." -ForegroundColor Red
    exit 1
}
Write-Host "Nap xong. Doi khoang 20 giay cho hub noi Wi-Fi, roi chon 1 trong START_HERE.bat de chay gateway." -ForegroundColor Green