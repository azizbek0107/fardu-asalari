# Starts or stops the local development services: PostgreSQL (5440), API (8020) and the background worker.
#
#   powershell -File scripts\dev-services.ps1 start     (also run automatically at Windows logon)
#   powershell -File scripts\dev-services.ps1 stop
#   powershell -File scripts\dev-services.ps1 status
#
# Logs: %USERPROFILE%\.asalari\logs
param([ValidateSet("start", "stop", "status")][string]$Action = "start")

$ErrorActionPreference = "Stop"
$Root    = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Home_   = Join-Path $env:USERPROFILE ".asalari"
# Portable PostgreSQL: ASALARI_PG_HOME, else ~\.asalari, else the one SportZal Pro installed (~\.sportzal).
# Both projects may share one server on port 5440: each has its own databases and role.
$PgHome  = if ($env:ASALARI_PG_HOME) { $env:ASALARI_PG_HOME }
           elseif (Test-Path (Join-Path $Home_ "pg17")) { $Home_ }
           else { Join-Path $env:USERPROFILE ".sportzal" }
$PgCtl   = Join-Path $PgHome "pg17\pgsql\bin\pg_ctl.exe"
$PgData  = Join-Path $PgHome "pgdata"
$Python  = Join-Path $env:USERPROFILE ".venvs\asalari\Scripts\python.exe"
$Logs    = Join-Path $Home_ "logs"
New-Item -ItemType Directory -Force $Logs | Out-Null

function Write-Log([string]$Text) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Text" | Add-Content (Join-Path $Logs "services.log")
    Write-Output $Text
}

function Test-Port([int]$Port) {
    [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

# Processes of this project only, found by their command line.
function Get-ServiceProcess([string]$Pattern) {
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like "*$Pattern*" -and $_.CommandLine -like "*.venvs\asalari*" }
}

function Start-Hidden([string]$Name, [string[]]$Arguments) {
    Start-Process -FilePath $Python -ArgumentList $Arguments -WorkingDirectory $Backend -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $Logs "$Name.out.log") -RedirectStandardError (Join-Path $Logs "$Name.log")
}

switch ($Action) {
    "start" {
        if (-not (Test-Port 5440)) {
            # Not `& pg_ctl`: the server inherits the output pipe, so the call would never return.
            Start-Process -FilePath $PgCtl -WindowStyle Hidden -ArgumentList @(
                "-D", "`"$PgData`"", "-l", "`"$(Join-Path $PgHome 'pg.log')`"",
                "-o", "`"-p 5440 -c listen_addresses=127.0.0.1`"", "start")
            foreach ($i in 1..60) { if (Test-Port 5440) { break }; Start-Sleep -Seconds 1 }
            if (-not (Test-Port 5440)) { Write-Log "PostgreSQL did not start, see $PgHome\pg.log"; exit 1 }
            Write-Log "PostgreSQL started"
        }
        if (-not (Test-Port 8020)) {
            Start-Hidden "api" @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8020")
            Write-Log "API started"
        }
        if (-not (Get-ServiceProcess "app.worker")) {
            Start-Hidden "worker" @("-m", "app.worker")
            Write-Log "Worker started"
        }
        foreach ($i in 1..30) {
            try {
                if ((Invoke-RestMethod "http://127.0.0.1:8020/health/ready" -TimeoutSec 2).status -eq "ready") {
                    Write-Log "Ready: http://127.0.0.1:8020"; break
                }
            } catch { Start-Sleep -Seconds 1 }
        }
    }
    "stop" {
        Get-ServiceProcess "uvicorn app.main:app" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
        Get-ServiceProcess "app.worker" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
        if (Test-Port 5440) { Start-Process -FilePath $PgCtl -ArgumentList @("-D", "`"$PgData`"", "-m", "fast", "stop") -WindowStyle Hidden -Wait }
        Write-Log "Services stopped"
    }
    "status" {
        "PostgreSQL 5440: $(if (Test-Port 5440) {'ishlayapti'} else {'to''xtagan'})"
        "API 8020:        $(if (Test-Port 8020) {'ishlayapti'} else {'to''xtagan'})"
        "Worker:          $(if (Get-ServiceProcess 'app.worker') {'ishlayapti'} else {'to''xtagan'})"
    }
}
