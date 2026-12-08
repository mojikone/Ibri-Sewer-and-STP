# W19 shared server watchdog (2026-12-08). Keeps the app server (python -m sewerapp.api on 127.0.0.1:8765) and its
# Cloudflare tunnel ("w19", config in ~/.cloudflared/config.yml) running: every minute it starts whichever is missing.
# It never stops anything: a server that is busy but listening is left alone.
# Run by the scheduled task "W19 sewer server watchdog" (at logon, and every 5 minutes in case this script itself was
# stopped; a second copy exits at once). Log: %LOCALAPPDATA%\w19_server\watchdog.log.
# To restart the server after a code change: stop the python process listening on 8765; this starts a fresh one within
# a minute. To stop for good: Disable-ScheduledTask -TaskName "W19 sewer server watchdog", then stop the two processes.

$ErrorActionPreference = "SilentlyContinue"
$App  = Split-Path -Parent $PSScriptRoot                                   # the "W19 sewer design app" folder
$Srv  = Join-Path $env:LOCALAPPDATA "w19_server"
$Logs = Join-Path $Srv "logs"
$Cf   = Join-Path $env:LOCALAPPDATA "cloudflared\cloudflared.exe"
$CfCfg = Join-Path $env:USERPROFILE ".cloudflared\config.yml"
$CfLog = Join-Path $env:LOCALAPPDATA "cloudflared\w19.log"
$Port = 8765

$mutex = New-Object System.Threading.Mutex($false, "Local\w19_server_watchdog")
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { exit 0 }                                                   # another copy is already watching

New-Item -ItemType Directory -Force -Path $Logs | Out-Null
function Write-Log([string]$s) { Add-Content -Path (Join-Path $Srv "watchdog.log") -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $s) }

function Test-Server { [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) }
function Test-Tunnel {
    [bool](Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" | Where-Object { $_.CommandLine -match '\brun\s+w19\b' })
}

function Start-Server {
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    foreach ($f in "out.log", "err.log") {                                 # keep the previous run's log
        $p = Join-Path $Srv $f
        if (Test-Path $p) { Move-Item $p (Join-Path $Logs ("{0}_{1}" -f $stamp, $f)) -Force }
    }
    Get-ChildItem $Logs -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-60) } | Remove-Item -Force
    $py = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $py) { Write-Log "python not found on PATH: server not started"; return }
    Start-Process $py -ArgumentList "-m", "sewerapp.api" -WorkingDirectory $App -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $Srv "out.log") -RedirectStandardError (Join-Path $Srv "err.log")
    Write-Log "server was not running: started"
}

function Start-Tunnel {
    if (-not (Test-Path $Cf) -or -not (Test-Path $CfCfg)) { Write-Log "cloudflared or its config missing: tunnel not started"; return }
    Start-Process $Cf -ArgumentList "tunnel", "--no-autoupdate", "--config", $CfCfg, "--logfile", $CfLog, "run", "w19" -WindowStyle Hidden
    Write-Log "tunnel was not running: started"
}

Write-Log "watchdog started (pid $PID)"
while ($true) {
    if (-not (Test-Server)) { Start-Server; Start-Sleep -Seconds 30 }        # give uvicorn time to bind the port
    if (-not (Test-Tunnel)) { Start-Tunnel }
    Start-Sleep -Seconds 60
}
