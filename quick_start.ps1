# Start the Dashboard from its project directory.
param([switch]$Lan)

Push-Location -LiteralPath $PSScriptRoot
try {
    $launcher = Join-Path $PSScriptRoot 'run.py'
    $launchArgs = @()
    if ($Lan) {
        $launchArgs += '--lan'
    }
    & python $launcher @launchArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
