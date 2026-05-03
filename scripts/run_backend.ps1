$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"

Set-Location $Backend

if (!(Test-Path $Python)) {
  python -m venv .venv
}

& $Python -m pip install -r requirements.txt
& $Python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
