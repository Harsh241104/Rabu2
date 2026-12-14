# Opt-in update task for signed MSI installations. Never invoked by the offline app.
param([switch]$Apply)
$ErrorActionPreference = 'Stop'
$app = Join-Path $env:LOCALAPPDATA 'Programs/Rabu/Rabu.exe'
if (!(Test-Path -LiteralPath $app)) { throw 'No per-user Rabu installation.' }
$current = Get-AuthenticodeSignature -LiteralPath $app
if ($current.Status -ne 'Valid') { throw 'Updates require a trusted signed Rabu installation.' }
$installed = @(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' |
    Where-Object { $_.DisplayName -eq 'Rabu' -and $_.Publisher -eq 'Rabu' })
if ($installed.Count -ne 1) { throw 'Cannot establish the installed MSI version.' }
$release = Invoke-RestMethod -Uri 'https://api.github.com/repos/Harsh241104/Rabu2/releases/latest' -TimeoutSec 25
if ($release.draft -or $release.prerelease -or $release.tag_name -cnotmatch '^v(\d+\.\d+\.\d+)$') {
    throw 'No stable version available.'
}
$version = [version]$Matches[1]
if ($version -le [version]$installed[0].DisplayVersion) { Write-Output 'Rabu is up to date.'; return }
$name = "Rabu-$version.msi"
$assets = @($release.assets | Where-Object { $_.name -ceq $name })
if ($assets.Count -ne 1 -or $assets[0].digest -notmatch '^sha256:([0-9a-f]{64})$') {
    throw 'Expected a single MSI with a published SHA-256 digest.'
}
$digest = $Matches[1]
if (!$Apply) { Write-Output "Rabu $version available. Close the application before applying."; return }
if (Get-Process Rabu -ErrorAction SilentlyContinue) { throw 'Close Rabu before updating.' }
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("rabu-update-" + [guid]::NewGuid()))
$file = Join-Path $work.FullName $name
try {
    Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/Harsh241104/Rabu2/releases/download/v$version/$name" -OutFile $file -TimeoutSec 300
    if ((Get-FileHash -LiteralPath $file).Hash -ne $digest) { throw 'Unexpected installer digest.' }
    $sig = Get-AuthenticodeSignature -LiteralPath $file
    if ($sig.Status -ne 'Valid' -or !$sig.TimeStamperCertificate -or
        $sig.SignerCertificate.Thumbprint -ne $current.SignerCertificate.Thumbprint) {
        throw 'Installer signing certificate is missing, changed or untrusted.'
    }
    $run = Start-Process msiexec.exe -ArgumentList "/i `"$file`" /passive /norestart" -Wait -PassThru
    if ($run.ExitCode -notin 0,3010) { throw "Update failed $($run.ExitCode)" }
} finally {
    if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    Remove-Item -LiteralPath $work.FullName
}
