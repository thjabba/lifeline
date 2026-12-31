# Asks for the disc image and a folder, fetches a portable Python into that folder, then hands over to install.py.
# Nothing is installed system-wide: no registry, no shortcuts, no PATH. To remove everything, delete the folder.
param([string]$Iso, [string]$Folder, [string]$Game, [string]$Exe, [switch]$SkipModel, [switch]$Check)
$ErrorActionPreference = 'Stop'
$Python = @{ Name = 'python-3.14.6-embed-amd64.zip'; Url = 'https://www.python.org/ftp/python/3.14.6/python-3.14.6-embed-amd64.zip'; Sha256 = 'df901e84a896ff1ee720ad03377e0c8d8c2244fda79808aeeaff6316df1cb75c' }
Add-Type -AssemblyName System.Windows.Forms

if (-not $Game -and -not $Iso) {
    Write-Host 'Choose your Lifeline disc image (USA, SLUS-20848)...'
    $d = New-Object System.Windows.Forms.OpenFileDialog
    $d.Title = 'Your Lifeline disc image (USA, SLUS-20848)'; $d.Filter = 'Disc image (*.iso)|*.iso'
    if ($d.ShowDialog() -ne 'OK') { Write-Host 'Cancelled.'; exit 1 }
    $Iso = $d.FileName
}
if ($Game) { $Folder = $Game }
if (-not $Folder) {
    Write-Host 'Choose an empty folder for the game (about 30 GB)...'
    $d = New-Object System.Windows.Forms.FolderBrowserDialog
    $d.Description = 'Choose an empty folder for the game. It needs about 30 GB.'
    if ($d.ShowDialog() -ne 'OK') { Write-Host 'Cancelled.'; exit 1 }
    $Folder = $d.SelectedPath
}
$Folder = [IO.Path]::GetFullPath($Folder)
$rio = Join-Path $Folder 'rio'; $down = Join-Path $rio 'downloads'; $py = Join-Path $rio 'python'
New-Item -ItemType Directory -Force $down, $py | Out-Null

if (-not (Test-Path (Join-Path $py 'python.exe'))) {
    $zip = Join-Path $down $Python.Name
    if (-not (Test-Path $zip) -or (Get-FileHash $zip -Algorithm SHA256).Hash -ne $Python.Sha256) {
        Write-Host 'Downloading portable Python...'
        & curl.exe -L --fail --retry 5 -o $zip $Python.Url
        if ($LASTEXITCODE -ne 0) { throw 'Could not download Python.' }
    }
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $Python.Sha256) { throw 'The Python archive is damaged: run the installer again.' }
    Expand-Archive -LiteralPath $zip -DestinationPath $py -Force
    # Without this file Python looks for scripts next to themselves, as Rio's program expects.
    Remove-Item (Join-Path $py 'python314._pth')
}
$a = @('-X', 'utf8', '-B', (Join-Path $PSScriptRoot 'install.py'), '--folder', $Folder)
if ($Iso) { $a += @('--iso', $Iso) }
if ($Exe) { $a += @('--exe', $Exe) }
if ($SkipModel) { $a += '--skip-model' }
if ($Check) { $a += '--check' }
& (Join-Path $py 'python.exe') @a
exit $LASTEXITCODE
