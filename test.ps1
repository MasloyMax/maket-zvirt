param(
    [ValidateSet('all', 'api', 'ui')]
    [string]$Suite = 'all',
    [switch]$Headed
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython -PathType Leaf)) {
    throw 'First run .\setup.ps1 to install the test dependencies.'
}

$testArguments = @('-m', 'pytest', 'tests', '-v')
if ($Suite -ne 'all') {
    $testArguments += @('-m', $Suite)
}
if ($Headed) {
    $testArguments += '--headed'
}

Push-Location -LiteralPath $projectRoot
try {
    & $projectPython @testArguments
    if ($LASTEXITCODE -eq 5) {
        Write-Host 'No tests collected yet. Create your first test_*.py file in tests/.'
    }
    elseif ($LASTEXITCODE -ne 0) {
        throw "Tests finished with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
