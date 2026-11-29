# Guided voice test on the hub microphone (HANDOFF.md section 6.1).
. "$PSScriptRoot\common.ps1"
$tools = Join-Path $Root 'tools'
$py = Initialize-Venv $tools 'serial'
$dev = Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -like 'USB\VID_303A&PID_1001*' -and $_.Name -match '\((COM\d+)\)' } | Select-Object -First 1
$port = $null
if ($dev) { [void]($dev.Name -match '\((COM\d+)\)'); $port = $Matches[1] }
if (-not $port) { $port = Read-Host "Nhap cong COM cua hub (vi du COM5)" }
Write-Host "Dung cach hub 30-40 cm, phong yen tinh. Script se bao 'SAY: <lenh>', ban doc lenh do. Bat dau sau 5 giay."
Set-Location $tools
& $py voice_test.py $port 8
