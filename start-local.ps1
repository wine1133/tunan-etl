$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$reqHash = (Get-FileHash -Algorithm SHA256 (Join-Path $root "backend\requirements.txt")).Hash
$hashFile = Join-Path $root ".venv\.deps_hash"
if (-not (Test-Path $venvPython)) {
    python -m venv .venv
    & $venvPython -m pip install -r backend\requirements.txt -q
    Set-Content -Encoding UTF8 $hashFile $reqHash
} elseif (-not (Test-Path $hashFile) -or ((Get-Content -Raw $hashFile).Trim() -ne $reqHash)) {
    & $venvPython -m pip install -r backend\requirements.txt -q
    Set-Content -Encoding UTF8 $hashFile $reqHash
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
$env:TUNAN_FRONTEND_DIST = Join-Path $root "frontend\dist"
Set-Location backend
Write-Host "兔南本地服务: http://127.0.0.1:9090" -ForegroundColor Green
Write-Host "演示账号: admin / tunan2026" -ForegroundColor Gray
& $venvPython -m uvicorn app.main:app --host 0.0.0.0 --port 9090
