param(
    [switch]$InstallBuilder
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project environment not found. Run: python -m venv .venv"
}

Set-Location -LiteralPath $projectRoot
if ($InstallBuilder) {
    & $python -m pip install "pyinstaller>=6"
}

& $python -m PyInstaller --noconfirm --clean --windowed --name Rabu --paths src --add-data "demo;demo" --add-data "src/rabu/desktop/companion.png;rabu/desktop" --add-data "src/rabu/desktop/snore.wav;rabu/desktop" src/rabu/desktop_entry.py
if ($LASTEXITCODE -ne 0) {
    throw "Windows packaging failed with exit code $LASTEXITCODE"
}

Write-Host "Package created under dist\Rabu"
