param(
    [string]$Python = '',
    [switch]$SkipBrowser
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'

function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $Program"
    }
}

if (-not (Test-Path -LiteralPath $projectPython -PathType Leaf)) {
    Write-Host 'Creating an isolated Python environment...'
    if ($Python) {
        Invoke-Checked -Program $Python -Arguments @('-m', 'venv', (Join-Path $projectRoot '.venv'))
    }
    elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
        Invoke-Checked -Program 'py.exe' -Arguments @('-3', '-m', 'venv', (Join-Path $projectRoot '.venv'))
    }
    else {
        throw 'Python was not found. Install Python or pass -Python with the full path to python.exe.'
    }
}

Write-Host 'Installing practice and verification dependencies...'
Invoke-Checked -Program $projectPython -Arguments @('-m', 'pip', 'install', '-r', (Join-Path $projectRoot 'requirements-test.txt'))
if (-not $SkipBrowser) {
    Write-Host 'Installing Chromium for Playwright...'
    Invoke-Checked -Program $projectPython -Arguments @('-m', 'playwright', 'install', 'chromium')
}
Write-Host ''
Write-Host 'Ready. Start the application with .\start.ps1'
Write-Host 'Write your tests in tests/ and run them with .\test.ps1'
