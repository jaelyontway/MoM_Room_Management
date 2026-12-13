# Start the Dashboard from the project directory. The existing launcher defaults to LAN access.
param([switch]$Local)

Push-Location -LiteralPath $PSScriptRoot
try {
    $launcher = Join-Path $PSScriptRoot 'run.py'
    $launchArgs = @()
    if (-not $Local) {
        $launchArgs += '--lan'
    }
    & python $launcher @launchArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
