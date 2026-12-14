param(
    [Parameter(Mandatory)][string]$Exe,
    [ValidateRange(1,1440)][int]$Minutes = 480
)
$ErrorActionPreference = 'Stop'
$binary = (Resolve-Path -LiteralPath $Exe).Path
$root = Join-Path (Split-Path $PSScriptRoot) 'dist'
$work = New-Item -ItemType Directory -Path (Join-Path $root ("soak-" + [guid]::NewGuid()))
$report = Join-Path $work.FullName 'samples.csv'
$status = Join-Path $work.FullName 'status.txt'
$previous = $env:QT_QPA_PLATFORM
$env:QT_QPA_PLATFORM = 'offscreen'
try {
    $process = Start-Process -FilePath $binary -ArgumentList '--demo-mode' -WorkingDirectory $work.FullName -WindowStyle Hidden -PassThru
    $watch = [Diagnostics.Stopwatch]::StartNew()
    "Running PID $($process.Id), $Minutes minutes, offline demo, offscreen" | Set-Content $status
    $count = 0
    do {
        Start-Sleep -Seconds 15
        $process.Refresh()
        if ($process.HasExited) { throw "Unexpected exit $($process.ExitCode)" }
        if (!$count -and !($process.Modules.ModuleName -contains 'Qt6Core.dll')) { throw 'Expected a Qt process' }
        [pscustomobject]@{
            Utc = [DateTime]::UtcNow.ToString('o')
            ElapsedSeconds = [math]::Round($watch.Elapsed.TotalSeconds, 1)
            WorkingSet = $process.WorkingSet64
            PrivateBytes = $process.PrivateMemorySize64
            Handles = $process.HandleCount
            CPUSeconds = $process.CPU
        } | Export-Csv -NoTypeInformation -Append -Path $report
        $count++
    } while ($watch.Elapsed.TotalMinutes -lt $Minutes)
    "Finished with $count samples. Review gaps, memory and handles before claiming stability." | Set-Content $status
} catch {
    "Stopped: $($_.Exception.Message)" | Set-Content $status
    throw
} finally {
    $env:QT_QPA_PLATFORM = $previous
    if ($process -and !$process.HasExited) { $process.Kill() }
}
