param(
    [switch]$InstallBuilder,
    [switch]$Verify,
    [string]$OutputRoot = "dist"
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
    if ($LASTEXITCODE) { throw "Builder install failed" }
}

$output = (New-Item -ItemType Directory -Force -Path $OutputRoot).FullName
$work = Join-Path $projectRoot ("build/package-" + [guid]::NewGuid())
if ((Test-Path -LiteralPath (Join-Path $output "Rabu")) -or ($Verify -and ((Test-Path -LiteralPath (Join-Path $output "Rabu-Windows.zip")) -or (Test-Path -LiteralPath (Join-Path $output "Rabu-Windows.zip.sha256"))))) {
    throw "Choose a fresh -OutputRoot to preserve the existing package."
}
& $python -m PyInstaller --distpath $output --workpath $work --specpath $work --windowed --name Rabu --paths src --add-data "$projectRoot/demo;demo" --add-data "$projectRoot/src/rabu/desktop/golden;rabu/desktop/golden" --add-data "$projectRoot/src/rabu/desktop/companion.png;rabu/desktop" --add-data "$projectRoot/src/rabu/desktop/snore.wav;rabu/desktop" src/rabu/desktop_entry.py
if ($LASTEXITCODE -ne 0) {
    throw "Windows packaging failed with exit code $LASTEXITCODE"
}

Write-Host "Package created under $output"
if ($Verify) {
    $zip = Join-Path $output "Rabu-Windows.zip"
    & $python -m zipfile -c $zip (Join-Path $output "Rabu")
    if ($LASTEXITCODE) { throw "ZIP creation failed" }
    & $python scripts/verify_archive.py $zip
    if ($LASTEXITCODE) { throw "Archive validation failed" }
    $clean = Join-Path $work "extracted"
    Expand-Archive -LiteralPath $zip -DestinationPath $clean
    $env:QT_QPA_PLATFORM = "offscreen"
    foreach ($case in "bug", "workflow") {
        $dir = New-Item -ItemType Directory -Path (Join-Path $work $case)
        $run = Start-Process -FilePath (Join-Path $clean "Rabu/Rabu.exe") -WorkingDirectory $dir.FullName -ArgumentList "--verify-demo","--scenario",$case -WindowStyle Hidden -PassThru
        if (-not $run.WaitForExit(60000)) { $run.Kill(); throw "Demo timeout for $case" }
        if ($run.ExitCode -ne 0) { throw "Demo failed for $case" }
        Write-Host "$case demo passed"
    }
}
