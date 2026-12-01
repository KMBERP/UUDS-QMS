' ══════════════════════════════════════════════════════════════
'  UUDS QMS Portal - 1-Click Silent Launcher (No Black Console)
' ══════════════════════════════════════════════════════════════
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
batFile = scriptDir & "\START_QMS_PORTAL.bat"

' 0 = hide console window, False = don't block
sh.Run """" & batFile & """", 0, False
