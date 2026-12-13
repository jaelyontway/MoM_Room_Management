# Restart a dec_spa Dashboard started through one of its Windows launchers.
param([switch]$Lan)

$ErrorActionPreference = 'Stop'
$launcher = Join-Path $PSScriptRoot 'run.py'
$python = (Get-Command python -CommandType Application).Source
$port = & $python $launcher --print-port
if ($LASTEXITCODE -ne 0 -or $port -notmatch '^\d+$') {
    throw 'Could not read the dec_spa Dashboard port.'
}

function Get-DashboardListener {
    $connections = netstat -ano -p TCP
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not inspect TCP listeners.'
    }
    $connections | ForEach-Object {
        if ($_ -match "^\s*TCP\s+\S+:${port}\s+\S+\s+LISTENING\s+(\d+)\s*$") {
            [int]$Matches[1]
        }
    } | Select-Object -Unique
}

$owners = @(Get-DashboardListener)
if ($owners.Count -gt 1) {
    throw "Multiple processes listen on port $port. Stop your Dashboard with Ctrl+C and retry."
}

$launchArgs = @('"{0}"' -f $launcher)
if ($owners.Count -eq 1) {
    $ownerId = $owners[0]
    $owner = Get-Process -Id $ownerId
    try {
        $details = Get-CimInstance Win32_Process -Filter "ProcessId = $ownerId"
    } catch {
        throw "Could not verify the process on port $port. Stop your Dashboard with Ctrl+C and retry."
    }
    $escapedLauncher = [regex]::Escape($launcher)
    $projectLauncher = '^(?:"[^"]+"|\S+)\s+(?:"' + $escapedLauncher + '"|' + $escapedLauncher + ')(?:\s+--lan)?\s*$'
    if ($owner.ProcessName -notmatch '^python(?:[\d.]+)?$' -or $details.CommandLine -notmatch $projectLauncher) {
        throw "Port $port is occupied by a process this script cannot verify. Stop your Dashboard with Ctrl+C and retry."
    }

    if ($details.CommandLine -match '\s--lan\s*$') {
        $Lan = $true
    }
    $owner.Refresh()
    if ($owner.HasExited -or $ownerId -notin @(Get-DashboardListener)) {
        throw "The listener changed while checking port $port. Retry the restart."
    }
    Stop-Process -InputObject $owner
    if (-not $owner.WaitForExit(5000)) {
        throw "The Dashboard did not stop. Check process $ownerId."
    }
}

if ($Lan) {
    $launchArgs += '--lan'
}
$server = Start-Process -FilePath $python -ArgumentList $launchArgs -WorkingDirectory $PSScriptRoot `
    -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'dashboard.stdout.log') `
    -RedirectStandardError (Join-Path $PSScriptRoot 'dashboard.stderr.log') -PassThru

$url = "http://127.0.0.1:$port"
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    if ($server.HasExited) {
        break
    }
    $listeners = @(Get-DashboardListener)
    if ($listeners.Count -eq 1 -and $listeners[0] -ne $server.Id) {
        # A Windows virtualenv can run Python through a redirector.
        $listener = Get-CimInstance Win32_Process -Filter "ProcessId = $($listeners[0])"
        if ($listener.ParentProcessId -ne $server.Id) {
            break
        }
    }
    if ($listeners.Count -eq 1) {
        try {
            $status = Invoke-RestMethod -Uri "$url/api/status" -TimeoutSec 2
            Write-Host "Dashboard ready at $url (Square API enabled: $($status.using_real_api))."
            exit 0
        } catch {
            # The listener may be up before the status endpoint is ready.
        }
    }
    Start-Sleep -Milliseconds 500
}

throw "Dashboard startup could not be verified at $url. See dashboard.stderr.log."
