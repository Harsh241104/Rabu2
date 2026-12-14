param([string]$Python = "python")
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot ".."))
& $Python -m ruff check src tests scripts/verify_archive.py
if ($LASTEXITCODE) { throw "Lint failed" }
& $Python -m ruff format --check src tests scripts/verify_archive.py
if ($LASTEXITCODE) { throw "Formatting failed" }
& $Python -m mypy src/rabu
if ($LASTEXITCODE) { throw "Type checking failed" }
& $Python -m pytest -q
if ($LASTEXITCODE) { throw "Tests failed" }
