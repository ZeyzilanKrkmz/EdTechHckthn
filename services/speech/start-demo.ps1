# Sesli Kiko demosu: ses servisi + API (Docker) + arayuz. Repo icinden calistirin.
#   powershell -ExecutionPolicy Bypass -File services\speech\start-demo.ps1 -EnvFile <kok .env yolu>
# Arayuz yamasi yalniz calisma klasorune uygulanir; commit edilmez (apps/web Zilan'in alani).
param(
    [string]$EnvFile = ".env",
    [string]$Python = "$env:LOCALAPPDATA\Temp\ktts\v\Scripts\python.exe",
    [string]$ModelCache = "$env:LOCALAPPDATA\Temp\ktts"
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $root

function Test-Url($url) {
    try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $url | Out-Null; $true } catch { $false }
}

if (-not (Test-Path $EnvFile)) { throw "Env dosyasi yok: $EnvFile (.env.example'i kopyalayip POSTGRES_PASSWORD doldurun)." }
if (-not (Test-Path $Python)) { throw "Ses ortami yok: $Python (services\speech\README.md)." }

Write-Host "1/3 Ses servisi (8020)..."
if (-not (Test-Url "http://localhost:8020/health")) {
    if (Test-Path "$ModelCache\hf") {
        $env:HF_HOME = "$ModelCache\hf"
        $env:XDG_CACHE_HOME = "$ModelCache\cache"
        $env:HF_HUB_OFFLINE = "1"
    }
    Start-Process $Python -WorkingDirectory $root -WindowStyle Minimized -ArgumentList `
        "-m uvicorn app:build_app --factory --app-dir services/speech --host 127.0.0.1 --port 8020"
    foreach ($i in 1..90) { if (Test-Url "http://localhost:8020/health") { break }; Start-Sleep 2 }
    if (-not (Test-Url "http://localhost:8020/health")) { throw "Ses servisi acilmadi." }
}

Write-Host "2/3 API ve veritabani (8000)..."
# Ayri proje adi ve DB portu: baska calismalarin container ve verisine dokunmaz.
$env:POSTGRES_PORT = "5445"
docker compose -p kiko-ses --env-file $EnvFile up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw "API acilmadi. Docker Desktop acik mi, 8000 portu bos mu?" }

Write-Host "3/3 Arayuz (5173). Chrome'da acin: http://localhost:5173"
# PowerShell 5.1: git'in stderr ciktisi "Stop" modunda betigi durdurur; yalniz cikis koduna bakilir.
$ErrorActionPreference = "Continue"
cmd /c "git apply --reverse --check services/speech/web-integration.patch >nul 2>&1"
$applied = $LASTEXITCODE -eq 0
if (-not $applied) {
    git apply services/speech/web-integration.patch
    if ($LASTEXITCODE -ne 0) { throw "Yama uygulanamadi (arayuz degismis olabilir)." }
}
Set-Location "$root\apps\web"
if (-not (Test-Path node_modules)) { npm ci }
$env:VITE_SPEECH_URL = "http://localhost:8020"
$env:VITE_USE_MOCK = "false"
$env:VITE_API_BASE_URL = "http://localhost:8000"
npx vite --port 5173 --strictPort
