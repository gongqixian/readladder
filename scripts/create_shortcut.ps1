param([switch]$Autostart)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
$vbs = Join-Path $here 'start_platform.vbs'
if (-not (Test-Path $vbs)) { Write-Host ('missing launcher: ' + $vbs); exit 1 }
$name = 'ReadLadder ' + [char]0x5224 + [char]0x8BFB + [char]0x5E73 + [char]0x53F0 + '.lnk'
$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop $name
$lnk = $ws.CreateShortcut($lnkPath)
$lnk.TargetPath = 'wscript.exe'
$lnk.Arguments = '"' + $vbs + '"'
$lnk.WorkingDirectory = $root
$lnk.Description = 'ReadLadder colorimetric reader (local, no terminal)'
$lnk.Save()
Write-Host ('shortcut -> ' + $lnkPath)
if ($Autostart) {
  $startup = [Environment]::GetFolderPath('Startup')
  Copy-Item -LiteralPath $lnkPath -Destination (Join-Path $startup $name) -Force
  Write-Host ('autostart -> ' + $startup)
}