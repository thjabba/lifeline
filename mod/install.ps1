# Asks for the disc image and a folder, fetches a portable Python into that folder, then hands over to install.py.
# Nothing is installed system-wide: no registry, no shortcuts, no PATH. To remove everything, delete the folder.
#
#   install.ps1 -Iso <image.iso> -Folder <folder>     from your disc image
#   install.ps1 -Game <folder>                        into an existing installation of the port, or to resume or update
#   install.ps1 -Game <folder> -Check                 only verify an installation
#   -Exe <file>   use this lifeline.exe     -SkipModel   everything except the 17 GB language model
[CmdletBinding()]
param([string]$Iso, [string]$Folder, [string]$Game, [string]$Exe, [switch]$SkipModel, [switch]$Check)
$ErrorActionPreference = 'Stop'
$Python = @{ Name = 'python-3.14.6-embed-amd64.zip'; Url = 'https://www.python.org/ftp/python/3.14.6/python-3.14.6-embed-amd64.zip'; Sha256 = 'df901e84a896ff1ee720ad03377e0c8d8c2244fda79808aeeaff6316df1cb75c' }

function Resolve-Full([string]$p) {
    if (-not $p) { return $p }
    # A path ending in \ inside double quotes swallows the closing quote, and sometimes the next arguments too.
    $p = $p.TrimEnd('"', ' ')
    if ($p.Contains('"')) { Write-Host "STOPPED: remove the final \ from this path: $p"; exit 1 }
    $p = $PSCmdlet.GetUnresolvedProviderPathFromPSPath($p.Replace('[', '`[').Replace(']', '`]')).Replace('`[', '[').Replace('`]', ']')
    if ($p.Length -gt 3) { $p = $p.TrimEnd('\') }
    $p
}
function Test-Ours([string]$p) { (Test-Path -LiteralPath (Join-Path $p 'rio')) -or (Test-Path -LiteralPath (Join-Path $p 'data\resources.tsv')) }
function Get-Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }

if ($Game) { $Folder = $Game }
if ($Check -and -not $Folder) { Write-Host 'Add -Game with the folder to check.'; exit 1 }
$ready = $Folder -and (Test-Path -LiteralPath (Join-Path (Resolve-Full $Folder) 'data\resources.tsv'))
if (-not $Iso -and -not $Game -and -not $ready -and -not $Check) {
    Add-Type -AssemblyName System.Windows.Forms
    Write-Host 'Choose your Lifeline disc image (USA, SLUS-20848)...'
    $d = New-Object System.Windows.Forms.OpenFileDialog
    $d.Title = 'Your Lifeline disc image (USA, SLUS-20848)'; $d.Filter = 'Disc image (*.iso)|*.iso'
    if ($d.ShowDialog() -ne 'OK') { Write-Host 'Cancelled.'; exit 1 }
    $Iso = $d.FileName
}
if (-not $Folder) {
    Add-Type -AssemblyName System.Windows.Forms
    Write-Host 'Choose where to put the game (35 GB free)...'
    $d = New-Object System.Windows.Forms.FolderBrowserDialog
    $d.Description = 'Choose where to put the game. It needs 35 GB. If the folder is not empty, a new "Lifeline" folder is made inside it.'
    if ($d.ShowDialog() -ne 'OK') { Write-Host 'Cancelled.'; exit 1 }
    $Folder = $d.SelectedPath
}
$Folder = Resolve-Full $Folder; $Iso = Resolve-Full $Iso; $Exe = Resolve-Full $Exe
if ($Game -and -not (Test-Ours $Folder)) { Write-Host "There is no converted game in $Folder"; exit 1 }
# Never mix with other files: the whole folder is meant to be deleted when you no longer want the game.
if (-not (Test-Ours $Folder) -and (Test-Path -LiteralPath $Folder) -and (Get-ChildItem -LiteralPath $Folder -Force | Select-Object -First 1)) {
    $Folder = Join-Path $Folder 'Lifeline'
    if ((Test-Path -LiteralPath $Folder) -and -not (Test-Ours $Folder) -and (Get-ChildItem -LiteralPath $Folder -Force | Select-Object -First 1)) {
        Write-Host "$Folder already exists and holds something else. Choose an empty folder."; exit 1
    }
}
Write-Host "Folder: $Folder"
$rio = Join-Path $Folder 'rio'; $down = Join-Path $rio 'downloads'; $py = Join-Path $rio 'python'
[void][IO.Directory]::CreateDirectory($down)

if (-not (Test-Path -LiteralPath (Join-Path $py 'complete.txt'))) {
    $zip = Join-Path $down $Python.Name
    if (-not (Test-Path -LiteralPath $zip) -or (Get-Sha $zip) -ne $Python.Sha256) {
        Write-Host 'Downloading portable Python...'
        $ErrorActionPreference = 'Continue'   # curl shows its progress on the error stream
        & curl.exe -L --fail --retry 5 -o $zip $Python.Url
        $ErrorActionPreference = 'Stop'
        if ($LASTEXITCODE -ne 0) { Write-Host 'STOPPED: could not download Python. Check the connection and run this again.'; exit 1 }
    }
    if ((Get-Sha $zip) -ne $Python.Sha256) { [IO.File]::Delete($zip); Write-Host 'STOPPED: the Python archive arrived damaged. Run this again.'; exit 1 }
    if (Test-Path -LiteralPath $py) { [IO.Directory]::Delete($py, $true) }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $py)
    # Without this file Python looks for modules next to each script, as Rio's program expects.
    [IO.File]::Delete((Join-Path $py 'python314._pth'))
    [IO.File]::WriteAllText((Join-Path $py 'complete.txt'), "Python 3.14.6`r`n")
}
$a = @('-X', 'utf8', '-B', (Join-Path $PSScriptRoot 'install.py'), '--folder', $Folder)
if ($Iso) { $a += @('--iso', $Iso) }
if ($Exe) { $a += @('--exe', $Exe) }
if ($SkipModel) { $a += '--skip-model' }
if ($Check) { $a += '--check' }
$ErrorActionPreference = 'Continue'
& (Join-Path $py 'python.exe') @a
exit $LASTEXITCODE
