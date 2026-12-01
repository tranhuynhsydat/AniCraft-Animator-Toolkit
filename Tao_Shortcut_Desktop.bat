@echo off
chcp 65001 >nul
setlocal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$desk = [Environment]::GetFolderPath('Desktop'); " ^
  "$s1 = $ws.CreateShortcut(\"$desk\AniCraft.lnk\"); " ^
  "$s1.TargetPath = '%ROOT%\app\anicraft.exe'; " ^
  "$s1.Arguments = '--control 9878'; " ^
  "$s1.WorkingDirectory = '%ROOT%\app'; " ^
  "$s1.Save(); " ^
  "$s2 = $ws.CreateShortcut(\"$desk\TOOL_LM_PHIM (AniCraft).lnk\"); " ^
  "$s2.TargetPath = '%ROOT%\Mo_AniCraft_Tool.bat'; " ^
  "$s2.WorkingDirectory = '%ROOT%'; " ^
  "$s2.IconLocation = '%ROOT%\app\anicraft.exe,0'; " ^
  "$s2.Save();"

echo [OK] Da tao shortcut AniCraft va TOOL_LM_PHIM ^(AniCraft^) tren Desktop!
