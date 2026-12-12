param([int]$Port = 0)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = (Get-Command python -ErrorAction Stop).Source
& $pythonExe (Join-Path $repoRoot 'src/local_app.py') --port $Port
exit $LASTEXITCODE

