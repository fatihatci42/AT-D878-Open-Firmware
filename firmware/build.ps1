$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BuildScript = Join-Path $ProjectRoot "scripts\build.py"
$PythonCommand = Get-Command python -ErrorAction SilentlyContinue

if (-not $PythonCommand) {
    Write-Error "Python bulunamadı. Python 3 kurulup PATH'e eklenmelidir."
    exit 1
}

& $PythonCommand.Source -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Firmware build için Python 3.10 veya üzeri gereklidir."
    exit 1
}

& $PythonCommand.Source $BuildScript
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
