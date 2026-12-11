param(
    [int]$Seconds = 10
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project environment not found. Run: python -m venv .venv"
}

$process = Start-Process -FilePath $python -ArgumentList @("-m", "rabu", "--desktop", "--demo-mode") -PassThru
try {
    Start-Sleep -Seconds 2
    $samples = @()
    for ($i = 0; $i -lt $Seconds; $i++) {
        $process.Refresh()
        if ($process.HasExited) { throw "Rabu exited before measurement completed." }
        $samples += [pscustomobject]@{
            Timestamp = Get-Date
            WorkingSetMB = [math]::Round($process.WorkingSet64 / 1MB, 1)
            PrivateMemoryMB = [math]::Round($process.PrivateMemorySize64 / 1MB, 1)
            CPUSeconds = [math]::Round($process.CPU, 2)
        }
        Start-Sleep -Seconds 1
    }
    $samples | Format-Table -AutoSize
    $samples | Export-Csv -NoTypeInformation -Path (Join-Path $projectRoot ".data\resource-measurements.csv")
} finally {
    if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
}
