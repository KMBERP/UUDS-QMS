$WshShell = New-Object -ComObject WScript.Shell
$ProjectDir = $PSScriptRoot
if (-not $ProjectDir) {
    $ProjectDir = Get-Location
}

$IconPath = Join-Path $ProjectDir "qms_icon.ico"
$VbsPath = Join-Path $ProjectDir "START_QMS_PORTAL_SILENT.vbs"

# 1. Create shortcut in project folder
$ProjectShortcut = $WshShell.CreateShortcut((Join-Path $ProjectDir "UUDS QMS Portal.lnk"))
$ProjectShortcut.TargetPath = $VbsPath
$ProjectShortcut.WorkingDirectory = $ProjectDir
$ProjectShortcut.IconLocation = "$IconPath, 0"
$ProjectShortcut.Description = "UUDS Aero DWC - Quality Management System Portal"
$ProjectShortcut.Save()

# 2. Create shortcut on User Desktop
$DesktopPath = [System.Environment]::GetFolderPath('Desktop')
$DesktopShortcut = $WshShell.CreateShortcut((Join-Path $DesktopPath "UUDS QMS Portal.lnk"))
$DesktopShortcut.TargetPath = $VbsPath
$DesktopShortcut.WorkingDirectory = $ProjectDir
$DesktopShortcut.IconLocation = "$IconPath, 0"
$DesktopShortcut.Description = "UUDS Aero DWC - Quality Management System Portal"
$DesktopShortcut.Save()

# Also update existing QMS.lnk on Desktop if it exists
$OldQms = Join-Path $DesktopPath "QMS.lnk"
if (Test-Path $OldQms) {
    $OldShortcut = $WshShell.CreateShortcut($OldQms)
    $OldShortcut.IconLocation = "$IconPath, 0"
    $OldShortcut.Save()
}

Write-Output "Desktop and folder shortcuts created with custom QMS icon!"
