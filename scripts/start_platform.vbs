' ReadLadder launcher: no console window, no terminal left open.
' Double-click this file (or use the desktop shortcut). If the platform is already
' running it only opens the browser. Uses the bundled python\ folder when present,
' otherwise a .venv or a Python 3.9+ on PATH with numpy and opencv.
Option Explicit
Dim sh, fso, here, root, py, cmd, url, http, ok, i
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
root = fso.GetParentFolderName(here)
url = "http://127.0.0.1:8770/"
ok = False
Set http = CreateObject("MSXML2.XMLHTTP")
On Error Resume Next
http.Open "GET", url & "api/health", False
http.Send
If Err.Number = 0 Then
  If http.Status = 200 Then ok = True
End If
Err.Clear
On Error GoTo 0
If Not ok Then
  py = fso.BuildPath(root, "python\pythonw.exe")            ' bundled runtime (release zip)
  If Not fso.FileExists(py) Then py = fso.BuildPath(root, ".venv\Scripts\pythonw.exe")
  If Not fso.FileExists(py) Then py = "pythonw.exe"
  sh.CurrentDirectory = root
  cmd = """" & py & """ """ & fso.BuildPath(here, "start_platform.py") & """ 8770"
  sh.Run cmd, 0, False
  For i = 1 To 40
    WScript.Sleep 500
    On Error Resume Next
    http.Open "GET", url & "api/health", False
    http.Send
    If Err.Number = 0 Then
      If http.Status = 200 Then ok = True
    End If
    Err.Clear
    On Error GoTo 0
    If ok Then Exit For
  Next
End If
sh.Run url, 1, False