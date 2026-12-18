$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    python -m venv .venv
    & $venvPython -m pip install -r backend\requirements.txt -q
}
if (-not (Test-Path frontend\node_modules)) {
    Push-Location frontend
    npm ci
    Pop-Location
}
Push-Location frontend
npm run build
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "前端构建失败" }
Pop-Location
$env:PYTHONPATH = Join-Path $root "backend"
Set-Location backend
Write-Host "本地服务: http://127.0.0.1:9090" -ForegroundColor Green
& $venvPython -m uvicorn app.main:app --host 0.0.0.0 --port 9090
