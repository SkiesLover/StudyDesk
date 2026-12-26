#requires -version 5.1
[CmdletBinding()]
param(
  [string]$PythonExe = '',
  [string]$ElectronZip = '',
  [switch]$NoShortcuts
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Assert-YCExit([string]$Action) {
  if ($LASTEXITCODE -ne 0) { throw "$Action failed with exit code $LASTEXITCODE" }
}
$src = $PSScriptRoot
$dest = Join-Path $env:LOCALAPPDATA 'YCStudyDesk-Source'
if ($env:OS -ne 'Windows_NT' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
  throw 'Use x64 PowerShell on Windows x64.'
}
if (Test-Path -LiteralPath $dest) { throw "Destination already exists. Nothing overwritten: $dest" }
if (!$PythonExe) {
  $PythonExe = & py.exe -3.12 -I -c 'import sys; print(sys.executable)'
  Assert-YCExit 'Looking up CPython 3.12'
}
$PythonExe = (Resolve-Path -LiteralPath $PythonExe).Path
& $PythonExe -I -c 'import sys, tkinter, ensurepip, struct; assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32 and sys.prefix==sys.base_prefix'
Assert-YCExit 'Checking full Python 3.12 x64 with Tk and pip'
$pyBase = Split-Path -Parent $PythonExe
if ($dest.StartsWith($pyBase+'\',[StringComparison]::OrdinalIgnoreCase)) {throw 'Choose a separate Python installation.'}
$node = (Get-Command node.exe -CommandType Application).Source
$npm = (Get-Command npm.cmd -CommandType Application).Source
& $node -e "if(process.arch!=='x64'||Number(process.versions.node.split('.')[0])<22)process.exit(1)"
Assert-YCExit 'Checking Node.js 22+ x64'
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$files = @('api.py','brain.py','bridge.py','cleanup.py','intelligence.py','jobs.py','library.py','lite.py','login_pref.py','management.py','notice.py','organize.py','reader.py','sections.py','shelves.py','ocr.ps1','YC-Library.ico','YC-Library256.png','StudioLauncher.cs','requirements.txt','brand-defaults.json')
foreach ($name in $files + @('studio\package-lock.json','studio\package.json','studio\main.cjs','studio\App.tsx','desktop-shell\index.js','desktop-shell\package.json')) {
  if (!(Test-Path -LiteralPath (Join-Path $src $name) -PathType Leaf)) {throw "Missing source: $name"}
}
if (!(Test-Path -LiteralPath $csc)) {throw 'Install .NET Framework 4.x with the C# compiler first.'}
if ($ElectronZip) {$ElectronZip = (Resolve-Path -LiteralPath $ElectronZip).Path}
$studio = Join-Path $dest 'studio'
$rt = Join-Path $dest 'runtime'
$shell = Join-Path $dest 'shell'
New-Item -ItemType Directory -Path $dest | Out-Null
New-Item -ItemType Directory -Path $studio,$rt | Out-Null
foreach ($name in $files) {Copy-Item -LiteralPath (Join-Path $src $name) -Destination $dest}
Get-ChildItem -LiteralPath (Join-Path $src 'studio') -File | Where-Object {
  $_.Extension -in '.css','.cjs','.tsx','.ts','.html' -or $_.Name -in 'package.json','package-lock.json'
} | Copy-Item -Destination $studio

Write-Host 'Preparing private Python runtime...'
Get-ChildItem -LiteralPath $pyBase -File | Where-Object {
  $_.Name -in 'python.exe','pythonw.exe','LICENSE.txt' -or $_.Name -match '^(python3(12)?|vcruntime140(_1)?)\.dll$'
} | Copy-Item -Destination $rt
foreach ($sub in 'Lib','DLLs','tcl') {
  & robocopy.exe (Join-Path $pyBase $sub) (Join-Path $rt $sub) /E /XJ /XD site-packages __pycache__ /XF *.pyc /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -ge 8) {throw "Cannot copy Python $sub"}
}
$py = Join-Path $rt 'python.exe'
& $py -I -c 'import sys,pathlib;assert pathlib.Path(sys.prefix).resolve()==pathlib.Path(sys.executable).resolve().parent'
Assert-YCExit 'Checking private interpreter'
& $py -I -m ensurepip
Assert-YCExit 'Preparing pip'
& $py -I -m pip --isolated install --disable-pip-version-check --no-deps --only-binary=:all: --target (Join-Path $rt 'Lib\site-packages') -r (Join-Path $dest 'requirements.txt')
Assert-YCExit 'Installing PDF and image wheels'
& $py -I -c 'import tkinter as tk,sqlite3,pymupdf; from PIL import ImageTk; t=tk.Tk();t.withdraw();t.destroy();d=pymupdf.open();d.new_page().get_pixmap();d.close()'
Assert-YCExit 'Checking Tcl/Tk, SQLite, PDF and image runtime'
Push-Location $studio
try {
  & $npm ci --include=optional --ignore-scripts --no-audit --no-fund
  Assert-YCExit 'Installing locked npm dependencies'
  & $node node_modules/esbuild/bin/esbuild App.tsx --bundle --minify --outfile=bundle.js
  Assert-YCExit 'Compiling the UI'
  & $node --check main.cjs
  Assert-YCExit 'Checking main.cjs'
} finally {Pop-Location}
if (!$ElectronZip) {
  $ElectronZip = Join-Path $dest 'electron-v45.8.2-win32-x64.zip'
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/electron/electron/releases/download/v45.8.2/electron-v45.8.2-win32-x64.zip' -OutFile $ElectronZip
}
$expected = '995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3'
if ((Get-FileHash -LiteralPath $ElectronZip -Algorithm SHA256).Hash -ne $expected) {throw 'Electron SHA-256 mismatch. Extraction refused.'}
Expand-Archive -LiteralPath $ElectronZip -DestinationPath $shell
Rename-Item -LiteralPath (Join-Path $shell 'electron.exe') -NewName 'YCStudyDesk.exe'
$entry = Join-Path $shell 'resources\app'
New-Item -ItemType Directory -Path $entry |Out-Null
foreach ($name in 'index.js','package.json') {Copy-Item -LiteralPath (Join-Path $src "desktop-shell\$name") -Destination $entry}
$icon = Join-Path $dest 'YC-Library.ico'
$defaults = Get-Content -LiteralPath (Join-Path $dest 'brand-defaults.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$label = $defaults.product
if (!$label -or $label.IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -ge 0) {throw 'Invalid product name'}
$art = if ($defaults.symbol) {$defaults.symbol} else {$defaults.logo}
if ($art) {
  if ($art -notmatch '^data:image/png;base64,[a-zA-Z0-9+/=]+$' -or $art.Length -gt 500000) {throw 'Invalid icon data'}
  $png = [Convert]::FromBase64String($art.Split(',')[1])
  $writer = New-Object IO.BinaryWriter([IO.File]::Open($icon,[IO.FileMode]::Create))
  try {
    $writer.Write([byte[]]@(0,0,1,0,1,0,0,0,0,0,1,0,32,0))
    $writer.Write([int]$png.Length)
    $writer.Write([int]22)
    $writer.Write($png)
  } finally {$writer.Dispose()}
}
$launcher = Join-Path $dest 'YCStudyDesk.exe'
& $csc /nologo /target:winexe /codepage:65001 "/win32icon:$icon" "/out:$launcher" (Join-Path $dest 'StudioLauncher.cs')
Assert-YCExit 'Compiling the launcher'
if (!$NoShortcuts) {
  $links = New-Object -ComObject WScript.Shell
  if (!$label -or $label.IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -ge 0) {throw 'Invalid product name'}
  foreach ($special in 'DesktopDirectory','Programs') {
    $lnk = Join-Path ([Environment]::GetFolderPath($special)) ($label+'.lnk')
    if (Test-Path -LiteralPath $lnk) {Write-Warning "Skipping existing shortcut $lnk";continue}
    $link = $links.CreateShortcut($lnk)
    $link.TargetPath = Join-Path $shell 'YCStudyDesk.exe'
    $link.WorkingDirectory = $dest
    $link.IconLocation = "$icon,0"
    $link.Save()
  }
}
Write-Host "Installed. Start manually: $launcher"

