param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8877,
    [string]$Database = '',
    [ValidateRange(0.01, 30)]
    [double]$OperationDelay = 1.5
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython -PathType Leaf)) {
    throw 'First run .\setup.ps1 to create the project environment.'
}

$serverArguments = @((Join-Path $projectRoot 'app.py'), '--port', "$Port", '--operation-delay', $OperationDelay.ToString([Globalization.CultureInfo]::InvariantCulture))
if ($Database) {
    $serverArguments += @('--db', $Database)
}
Write-Host "Maket zVirt: http://127.0.0.1:$Port"
Write-Host 'Stop the application with Ctrl+C in this window.'
& $projectPython @serverArguments
if ($LASTEXITCODE -ne 0) {
    throw "Application stopped with exit code $LASTEXITCODE."
}
