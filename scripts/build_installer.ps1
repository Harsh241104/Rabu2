param(
    [Parameter(Mandatory)][string]$OutputRoot,
    [Parameter(Mandatory)][string]$WixArchive,
    [string]$SigningThumbprint,
    [string]$TimestampUrl
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$python = (Resolve-Path .venv/Scripts/python.exe).Path
$version = & $python -c "from rabu import __version__; print(__version__)"
if ($LASTEXITCODE -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Missing application version' }
$out = (Resolve-Path -LiteralPath $OutputRoot).Path
$zip = Join-Path $out 'Rabu-Windows.zip'
$msi = Join-Path $out "Rabu-$version.msi"
if (Test-Path -LiteralPath $msi) { throw 'Preserving existing installer. Choose a fresh build.' }
$toolHash = '6AC824E1642D6F7277D0ED7EA09411A508F6116BA6FAE0AA5F2C7DAA2FF43D31'
if ((Get-FileHash -LiteralPath $WixArchive).Hash -ne $toolHash) { throw 'Expected WiX 3.14.1 binaries' }
$work = Join-Path $PWD ("build/msi-" + [guid]::NewGuid())
$tools = Join-Path $work 'tools'
$stage = Join-Path $work 'stage'
Expand-Archive -LiteralPath $WixArchive -DestinationPath $tools
& $python -m scripts.windows_installer $zip $stage $version
if ($LASTEXITCODE) { throw 'Installer input verification failed' }
function Set-RabuSignature([string]$File) {
    if (!$SigningThumbprint) { return }
    if ($SigningThumbprint -notmatch '^[A-Fa-f0-9]{40}$' -or $TimestampUrl -notmatch '^https://') {
        throw 'Provide a code signing certificate thumbprint and HTTPS timestamp service'
    }
    & signtool.exe sign /sha1 $SigningThumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $File
    if ($LASTEXITCODE) { throw 'Signing failed' }
    $sig = Get-AuthenticodeSignature -LiteralPath $File
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Thumbprint -ne $SigningThumbprint -or !$sig.TimeStamperCertificate) {
        throw 'Signature validation failed'
    }
}
Set-RabuSignature (Join-Path $stage 'Rabu/Rabu.exe')
$obj = Join-Path $stage 'Rabu.wixobj'
& "$tools/candle.exe" -nologo -out $obj (Join-Path $stage 'Rabu.wxs')
if ($LASTEXITCODE) { throw 'WiX compilation failed' }
$candidate = Join-Path $work "Rabu-$version.msi"
& "$tools/light.exe" -nologo -sval -spdb -out $candidate $obj
if ($LASTEXITCODE) { throw 'WiX linking failed' }
Set-RabuSignature $candidate
if (!$SigningThumbprint) { Write-Warning 'Unsigned local test installer. Do not auto-distribute.' }
Copy-Item -LiteralPath $candidate -Destination $msi
"$((Get-FileHash -LiteralPath $msi).Hash)  Rabu-$version.msi" | Set-Content "$msi.sha256" -Encoding ascii
Write-Output $msi
