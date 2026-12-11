param(
    [ValidateSet("desktop", "demo", "online")]
    [string]$Mode = "desktop",
    [ValidateSet("bug", "workflow")]
    [string]$Scenario = "bug",
    [string]$ImagePath = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $python)) {
    Write-Error "Project environment not found. Run: python -m venv .venv"
}

Set-Location -LiteralPath $projectRoot
$arguments = @("-m", "rabu")

switch ($Mode) {
    "desktop" {
        $arguments += @("--desktop")
    }
    "demo" {
        $arguments += @("--demo-mode", "--scenario", $Scenario)
    }
    "online" {
        if ([string]::IsNullOrWhiteSpace($ImagePath)) {
            Write-Error "Online mode requires -ImagePath .\approved-screen.png"
        }
        $arguments += @("--analyze", $ImagePath, "--plan-id", "latest")
    }
}

& $python @arguments
exit $LASTEXITCODE
