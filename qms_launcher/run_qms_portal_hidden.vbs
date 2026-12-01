' Launch QMS portal with NO visible black CMD window
' Shortcut target should point to this .vbs file

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
bat = scriptDir & "\run_qms_portal.bat"

' 0 = hide window, True = wait? False = do not wait
sh.Run """" & bat & """", 0, False
