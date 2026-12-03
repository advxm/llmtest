$ErrorActionPreference = "Stop"

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$localPython = Join-Path $env:LOCALAPPDATA "Python\bin\python.exe"

if (Test-Path -LiteralPath $localPython) {
    $pythonExe = $localPython
} else {
    $pythonCommand = Get-Command python -ErrorAction Stop
    $pythonExe = $pythonCommand.Source
}

Set-Location -LiteralPath $projectDir
& $pythonExe -m streamlit run app.py
