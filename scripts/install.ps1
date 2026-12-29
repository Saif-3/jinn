# Installs Jinn on Windows 10 or 11, or brings an installed one up to date. Needs no administrator.
# Everything goes to %LOCALAPPDATA%\Jinn (program, Python, models, what it learns) and %APPDATA%\Jinn (keys).
# Usage: powershell -ExecutionPolicy Bypass -File scripts\install.ps1 [-Quiet]
param([switch]$Quiet)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = Split-Path -Parent $PSScriptRoot
$data = if ($env:JINN_DATA) { $env:JINN_DATA } else { Join-Path $env:LOCALAPPDATA 'Jinn' }
$app = Join-Path $data 'app'
New-Item -ItemType Directory -Force $data, $app | Out-Null
function Say($text) { Write-Host "`n$text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE) { throw "$what did not work (code $LASTEXITCODE). Send a picture of this window." } }

if (-not [Environment]::Is64BitOperatingSystem) { throw 'Jinn needs a 64-bit Windows.' }

$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) {
    $uv = Join-Path $data 'bin\uv.exe'
    if (-not (Test-Path $uv)) {
        Say 'Getting uv, a small free program that brings Python (astral.sh/uv)'
        $env:UV_UNMANAGED_INSTALL = Join-Path $data 'bin'
        Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    }
}

if (-not (Test-Path "$env:SystemRoot\System32\msvcp140.dll") -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    Say 'The Microsoft Visual C++ runtime is missing. Windows may ask for your permission'
    winget install --id Microsoft.VCRedist.2015+.x64 --silent --accept-package-agreements --accept-source-agreements
}

Say 'Python 3.12 and what Jinn needs, about 2 GB. This takes a few minutes'
$python = Join-Path $data 'venvs\jinn\Scripts\python.exe'
if (-not (Test-Path $python)) { & $uv venv --python 3.12 (Join-Path $data 'venvs\jinn'); Check 'Python' }
& $uv pip install --python $python -r (Join-Path $root 'requirements\windows.txt'); Check 'Installing'

# Jinn runs from its own folder, so the downloaded one may be deleted afterwards.
if ((Resolve-Path $root).Path -ne (Resolve-Path $app).Path) {
    Say 'Copying Jinn'
    foreach ($part in 'src', 'scripts', 'requirements', 'tests', 'docs', '.github') {
        robocopy (Join-Path $root $part) (Join-Path $app $part) /MIR /NFL /NDL /NJH /NJS /NP /XD __pycache__ | Out-Null
        if ($LASTEXITCODE -ge 8) { throw 'Copying did not work. Close Jinn and try again.' }
    }
    $learned = Join-Path $root 'learned'  # what Jinn learned on another computer; it takes that in once, at its next start
    if (Test-Path $learned) { robocopy $learned (Join-Path $app 'learned') /MIR /NFL /NDL /NJH /NJS /NP | Out-Null }
    Copy-Item (Join-Path $root '*.md') $app -Force  # with its tests Jinn can mend itself
    $global:LASTEXITCODE = 0
}
$env:PYTHONPATH = Join-Path $app 'src'
$env:PYTHONUTF8 = '1'
& $python -m jinn --install; Check 'The shortcut'

if (-not $Quiet) {
    $known = (Get-Command ollama -ErrorAction SilentlyContinue) -or (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe")
    if (-not $known) {
        $yes = Read-Host "`nOllama runs the brain on this computer (free, about 1 GB). Install it now? [Y/n]"
        if ($yes -notmatch '^[nN]') {
            if (Get-Command winget -ErrorAction SilentlyContinue) { winget install --id Ollama.Ollama --accept-package-agreements --accept-source-agreements }
            else { Start-Process 'https://ollama.com/download' }
        }
    }
    & $python -m jinn.doctor
}
Say 'Done. Jinn is in the Start menu and on the desktop.'
Write-Host 'The first time: Settings, then "Models and set-up", then "Get all of them".'
