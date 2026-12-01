@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "APP_EXE=%~dp0app\anicraft.exe"
if not exist "%APP_EXE%" (
    echo [!] Chua co app\anicraft.exe. Dang chay cai dat...
    call "%~dp0CaiDat_va_Mo.bat"
    exit /b %ERRORLEVEL%
)

:: Dong bo plugin .wasm vao thu muc plugins cua AniCraft (Portable + AppData)
if exist "%~dp0plugins\*.wasm" (
    if not exist "%~dp0app\data\plugins" mkdir "%~dp0app\data\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%~dp0app\data\plugins\" >nul 2>&1
    if not exist "%APPDATA%\AniCraft\plugins" mkdir "%APPDATA%\AniCraft\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%APPDATA%\AniCraft\plugins\" >nul 2>&1
)

call "%~dp0scripts\find_python.bat"

start "" "%APP_EXE%" --control 9878
timeout /t 2 /nobreak >nul

if defined PY_GUI (
    start "" "%PY_GUI%" "%~dp0AniCraft_MovieTool.py"
) else (
    echo [!] Khong tim thay Python co tkinter de mo bang TOOL_LM_PHIM.
    echo Ban van co the dung truc tiep plugin .wasm trong menu Commands ^> Plug-ins cua AniCraft,
    echo hoac chay CaiDat_va_Mo.bat / cai Python tu python.org ^(co tich tcl/tk va Add to PATH^).
    pause
)
