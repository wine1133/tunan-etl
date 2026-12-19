$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$reqHash = (Get-FileHash -Algorithm SHA256 (Join-Path $root "backend\requirements.txt")).Hash
$hashFile = Join-Path $root ".venv\.deps_hash"
if (-not (Test-Path $venvPython)) {
    Write-Host "[1/4] 创建 Python 虚拟环境并安装依赖..." -ForegroundColor Cyan
    python -m venv .venv
    & $venvPython -m pip install --upgrade pip -q
    & $venvPython -m pip install -r backend\requirements.txt -q
    Set-Content -Encoding UTF8 $hashFile $reqHash
} elseif (-not (Test-Path $hashFile) -or ((Get-Content -Raw $hashFile).Trim() -ne $reqHash)) {
    Write-Host "[1/4] 同步 Python 依赖..." -ForegroundColor Cyan
    & $venvPython -m pip install -r backend\requirements.txt -q
    Set-Content -Encoding UTF8 $hashFile $reqHash
} else {
    Write-Host "[1/4] Python 环境已就绪" -ForegroundColor Green
}

if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) {
    Write-Host "[2/4] 安装前端依赖..." -ForegroundColor Cyan
    Push-Location frontend
    if (Test-Path package-lock.json) { npm ci } else { npm install }
    Pop-Location
} else {
    Write-Host "[2/4] 前端依赖已就绪" -ForegroundColor Green
}

Write-Host "[3/4] 构建前端生产包..." -ForegroundColor Cyan
Push-Location frontend
npm run build
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "前端构建失败" }
Pop-Location

Write-Host "[4/4] 启动后端与公网隧道守护进程..." -ForegroundColor Cyan
& $venvPython scripts\stop_online.py | Out-Host
$output = & $venvPython scripts\launch_online.py 2>&1
$exitCode = $LASTEXITCODE
$output | ForEach-Object { Write-Host $_ }
if ($exitCode -ne 0) { throw "公网发布失败，请查看 backend\data\online-launch.log" }

$url = Get-Content -Raw -Encoding UTF8 backend\data\public-url.txt
Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host " 兔南 TUNAN 已上线" -ForegroundColor Green
Write-Host " 公网地址: $($url.Trim())" -ForegroundColor Yellow
Write-Host " 本地地址: http://127.0.0.1:9090" -ForegroundColor Gray
Write-Host " 管理员:   admin / tunan2026" -ForegroundColor Gray
Write-Host " 架构师:   analyst / tunan2026" -ForegroundColor Gray
Write-Host " 停止服务: .\stop.ps1" -ForegroundColor Gray
Write-Host "==================================================" -ForegroundColor Green
