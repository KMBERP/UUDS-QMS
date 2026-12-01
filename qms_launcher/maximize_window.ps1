Add-Type -Namespace Win32Functions -Name Win32ShowWindowAsync -MemberDefinition @'
[DllImport("user32.dll")]
public static extern bool ShowWindowAsync(IntPtr hWnd, int nCmdShow);
'@

$p = Get-Process | Where-Object { $_.MainWindowTitle -ne '' -and $_.ProcessName -match 'msedge' } | Select-Object -First 1
if ($p) {
    # 3 = SW_MAXIMIZE
    [Win32Functions.Win32ShowWindowAsync]::ShowWindowAsync($p.MainWindowHandle, 3) | Out-Null
}
