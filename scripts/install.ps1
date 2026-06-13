# Installs LocalWinClip from the portable dist folder (no Inno Setup required).
param(
    [switch]$DesktopShortcut,
    [switch]$AutoStart,
    [switch]$LaunchNow = $true
)

$ErrorActionPreference = "Stop"

$SourceDir = Join-Path $PSScriptRoot "LocalWinClip"
$TargetDir = Join-Path $env:LOCALAPPDATA "Programs\LocalWinClip"
$ExeName = "LocalWinClip.exe"
$ExePath = Join-Path $TargetDir $ExeName

if (-not (Test-Path (Join-Path $SourceDir $ExeName))) {
    Write-Error "Missing $SourceDir\$ExeName. Run scripts\build.ps1 first."
}

Write-Host "Installing LocalWinClip to $TargetDir ..."

if (Test-Path $TargetDir) {
    Remove-Item $TargetDir -Recurse -Force
}
New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
Copy-Item -Path (Join-Path $SourceDir "*") -Destination $TargetDir -Recurse -Force

$WshShell = New-Object -ComObject WScript.Shell
$StartMenu = [Environment]::GetFolderPath("Programs")
$ShortcutPath = Join-Path $StartMenu "LocalWinClip.lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $ExePath
$Shortcut.WorkingDirectory = $TargetDir
$Shortcut.IconLocation = "$ExePath,0"
$Shortcut.Save()
Write-Host "Start menu shortcut created."

if ($DesktopShortcut) {
    $Desktop = [Environment]::GetFolderPath("Desktop")
    $DesktopLink = Join-Path $Desktop "LocalWinClip.lnk"
    $DesktopShortcutObj = $WshShell.CreateShortcut($DesktopLink)
    $DesktopShortcutObj.TargetPath = $ExePath
    $DesktopShortcutObj.WorkingDirectory = $TargetDir
    $DesktopShortcutObj.IconLocation = "$ExePath,0"
    $DesktopShortcutObj.Save()
    Write-Host "Desktop shortcut created."
}

if ($AutoStart) {
    $RunKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    Set-ItemProperty -Path $RunKey -Name "LocalWinClip" -Value "`"$ExePath`""
    Write-Host "Autostart enabled."
}

Write-Host ""
Write-Host "Installation complete."
Write-Host "LocalWinClip runs in the system tray near the clock."
Write-Host "Select text, then press Ctrl+Alt."

if ($LaunchNow) {
    Get-Process LocalWinClip -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 1
    Start-Process -FilePath $ExePath
}
