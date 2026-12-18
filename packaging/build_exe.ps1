# Gera o executavel portatil do DS4 Studio com PyInstaller (onefile, sem console).
# Uso: powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
param([string]$Version = "1.1.0")

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $python = Join-Path $root ".venv\Scripts\python.exe"
    if (-not (Test-Path $python)) {
        throw "Ambiente .venv nao encontrado. Crie o venv e instale requirements-build.txt."
    }
    $dist = Join-Path $root ".tmp\dist"
    $work = Join-Path $root ".tmp\build"
    $spec = Join-Path $root ".tmp\spec"
    New-Item -ItemType Directory -Force -Path $dist, $work, $spec, (Join-Path $root "assets") | Out-Null
    $staticSrc = Join-Path $root "app\static"
    $vendorSrc = Join-Path $root "app\vendor\vigembus"
    $iconSrc = Join-Path $root "app\static\favicon.ico"
    $versionFile = Join-Path $root "packaging\version_info.txt"
    $entryFile = Join-Path $root "ds4_studio.py"
    $logPath = Join-Path $root ".tmp\build.log"
    $arguments = @(
        "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "DS4 Studio",
        "--icon", $iconSrc,
        "--version-file", $versionFile,
        "--distpath", $dist,
        "--workpath", $work,
        "--specpath", $spec,
        "--add-data", "$staticSrc;app\static",
        "--add-data", "$vendorSrc;app\vendor\vigembus",
        "--collect-all", "vgamepad",
        "--collect-submodules", "aiohttp",
        "--hidden-import", "hid",
        $entryFile
    )
    & $python @arguments *> $logPath
    if ($LASTEXITCODE -ne 0) {
        Get-Content $logPath -Tail 25 | Write-Host
        throw "PyInstaller falhou com codigo $LASTEXITCODE"
    }
    Get-Content $logPath -Tail 3 | Write-Host
    $built = Join-Path $dist "DS4 Studio.exe"
    if (-not (Test-Path $built)) { throw "Executavel nao gerado: $built" }
    $assetName = "DS4-Studio-$Version.exe"
    $assetPath = Join-Path $root "assets\$assetName"
    Copy-Item -Force $built $assetPath
    $hash = (Get-FileHash -Algorithm SHA256 $assetPath).Hash.ToLowerInvariant()
    Set-Content -Encoding ASCII -NoNewline -Path (Join-Path $root "assets\DS4-Studio-$Version.sha256.txt") -Value "$hash  $assetName`n"
    Write-Host "OK: assets\$assetName ($((Get-Item $assetPath).Length) bytes)"
    Write-Host "SHA256: $hash"
}
finally {
    Pop-Location
}
