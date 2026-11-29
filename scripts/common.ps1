# Shared helpers (dot-sourced by the other scripts). Plain ASCII on purpose: Windows PowerShell 5.1 reads BOM-less files as ANSI.
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot -Parent

function Get-Python {
    foreach ($c in 'python', 'py') {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    throw "Khong tim thay Python. Cai Python 3.10+ tu python.org (tick 'Add python.exe to PATH') roi chay lai."
}

function Initialize-Venv([string]$dir, [string]$probe) {
    # Creates <dir>\.venv and installs requirements.txt once (or again if the probe import fails).
    $py = Join-Path $dir '.venv\Scripts\python.exe'
    if (-not (Test-Path $py)) {
        Write-Host "Tao moi truong Python trong $dir ..."
        & (Get-Python) -m venv (Join-Path $dir '.venv')
    }
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    & $py -c "import $probe" 2>&1 | Out-Null
    $code = $LASTEXITCODE
    $ErrorActionPreference = $old
    if ($code -ne 0) {
        Write-Host "Cai thu vien cho $dir (lan dau mat 1-3 phut, can Internet) ..."
        & $py -m pip install --quiet --upgrade pip
        & $py -m pip install --quiet -r (Join-Path $dir 'requirements.txt')
    }
    return $py
}

function Set-EnvKey([string]$file, [string]$key, [string]$value) {
    $lines = @()
    if (Test-Path $file) { $lines = @(Get-Content $file) }
    $found = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match "^\s*$key=") { $lines[$i] = "$key=$value"; $found = $true }
    }
    if (-not $found) { $lines += "$key=$value" }
    Set-Content -Path $file -Value $lines -Encoding ascii
}

function Get-EnvKey([string]$file, [string]$key) {
    if (-not (Test-Path $file)) { return '' }
    foreach ($l in Get-Content $file) { if ($l -match "^\s*$key=(.*)$") { return $Matches[1].Trim() } }
    return ''
}

function Get-LanInfo {
    # The adapter that has a default gateway = the network the PC really uses.
    $cfg = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address } |
           Sort-Object { if ($_.InterfaceAlias -match 'Wi-?Fi|WLAN|Wireless') { 0 } else { 1 } } | Select-Object -First 1
    if (-not $cfg) { throw "May chua noi mang. Noi Wi-Fi (cung mang voi hub) roi chay lai." }
    return [pscustomobject]@{ Ip = $cfg.IPv4Address[0].IPAddress; Alias = $cfg.InterfaceAlias }
}

function Test-Hub([string]$ip) {
    try {
        $r = Invoke-RestMethod -Uri "http://$ip/api/status" -TimeoutSec 2
        return ($null -ne $r.fw_version)
    } catch { return $false }
}

function Find-Hub([string]$lanIp) {
    $prefix = ($lanIp -split '\.')[0..2] -join '.'
    Write-Host "Dang tim hub trong mang $prefix.0/24 ..."
    $probes = 1..254 | ForEach-Object {
        $c = New-Object Net.Sockets.TcpClient
        [pscustomobject]@{ Ip = "$prefix.$_"; Client = $c; Task = $c.ConnectAsync("$prefix.$_", 80) }
    }
    try { [void][Threading.Tasks.Task]::WaitAll(@($probes.Task), 2500) } catch {}
    $open = @($probes | Where-Object { $_.Task.Status -eq 'RanToCompletion' -and $_.Client.Connected })
    $probes | ForEach-Object { $_.Client.Close() }
    foreach ($p in $open) { if (Test-Hub $p.Ip) { return $p.Ip } }
    return $null
}