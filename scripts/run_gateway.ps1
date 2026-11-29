# Starts the PC gateway: installs what is missing, finds the hub on this network, writes gateway\.env, opens the page.
param([switch]$DiscoverOnly)
. "$PSScriptRoot\common.ps1"
$gw  = Join-Path $Root 'gateway'
$envFile = Join-Path $gw '.env'

if (-not (Test-Path $envFile)) {
    Write-Host "Thieu file gateway\.env. Giai nen file IOT_Ass_..._PRIVATE.zip de len thu muc IOT_Ass (xem HANDOFF.md muc 2)." -ForegroundColor Red
    exit 1
}
if (-not (Get-EnvKey $envFile 'GATEWAY_TOKEN') -or (Get-EnvKey $envFile 'GATEWAY_TOKEN') -like '<*') {
    Write-Host "gateway\.env chua co GATEWAY_TOKEN." -ForegroundColor Red; exit 1
}

$lan = Get-LanInfo
Write-Host "May nay: $($lan.Ip) (mang '$($lan.Alias)')"

$hubUrl = Get-EnvKey $envFile 'HUB_URL'
$hubIp = $null
if ($hubUrl -match '^http://([\d\.]+)') { if (Test-Hub $Matches[1]) { $hubIp = $Matches[1] } }
if (-not $hubIp) { $hubIp = Find-Hub $lan.Ip }
if (-not $hubIp) {
    Write-Host "KHONG tim thay hub trong mang nay. Kiem tra: hub da cap dien va noi cung Wi-Fi voi may nay chua (hub chi noi Wi-Fi 2.4 GHz)." -ForegroundColor Red
    Write-Host "Neu hub dang giu Wi-Fi cua noi khac: cap dien cho hub, doi 45 giay, dung dien thoai noi mang SmartHome-Hub-Setup (mat khau smarthome1), mo http://192.168.4.1 va nhap Wi-Fi cua noi nay. (Hoac nap lai bang START_HERE.bat -> 2.)" -ForegroundColor Yellow
    exit 1
}
Write-Host "Tim thay hub: $hubIp" -ForegroundColor Green
Set-EnvKey $envFile 'HUB_URL' "http://$hubIp"
Set-EnvKey $envFile 'MQTT_BIND_ADDRESS' $lan.Ip
if (-not (Get-EnvKey $envFile 'GATEWAY_HTTPS')) { Set-EnvKey $envFile 'GATEWAY_HTTPS' '1' }
if (-not (Get-EnvKey $envFile 'VOICE_ON_HUB')) { Set-EnvKey $envFile 'VOICE_ON_HUB' '1' }
if (-not (Get-EnvKey $envFile 'GATEWAY_LOCAL_HTTP_PORT')) { Set-EnvKey $envFile 'GATEWAY_LOCAL_HTTP_PORT' '5000' }

$prof = Get-NetConnectionProfile -InterfaceAlias $lan.Alias -ErrorAction SilentlyContinue
if ($prof -and $prof.NetworkCategory -eq 'Public') {
    Write-Host "Luu y: mang nay dang o che do Public nen DIEN THOAI se khong mo duoc trang gateway (may tinh nay thi van dung binh thuong). Muon dung dien thoai: Settings > Network > Wi-Fi > mang nay > Private." -ForegroundColor Yellow
}
if ($DiscoverOnly) { Write-Host "(DiscoverOnly) da cap nhat .env, khong chay gateway."; exit 0 }

$py = Initialize-Venv $gw 'flask'
Write-Host "Mo trang: http://localhost:5000   (dien thoai: https://$($lan.Ip):5000)"
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', 'Start-Sleep 6; Start-Process http://localhost:5000'
Set-Location $gw
& $py gateway.py