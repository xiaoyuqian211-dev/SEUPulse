$Root = Split-Path -Parent $PSScriptRoot
$BackendScript = Join-Path $Root "scripts\run_backend.ps1"
$FrontendScript = Join-Path $Root "scripts\run_frontend.ps1"

Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$BackendScript`""
Start-Sleep -Seconds 3
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$FrontendScript`""
