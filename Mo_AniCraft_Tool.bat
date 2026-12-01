@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "APP_EXE=%~dp0app\anicraft.exe"
if not exist "%APP_EXE%" (
    echo [!] Chua co thu muc app\anicraft.exe. Dang chay cai dat...
    call "%~dp0CaiDat_va_Mo.bat"
    exit /b %ERRORLEVEL%
)

:: Dong bo plugin .wasm vao thu muc plugins cua AniCraft (ca Portable app\data\plugins & AppData)
if exist "%~dp0plugins\*.wasm" (
    if not exist "%~dp0app\data\plugins" mkdir "%~dp0app\data\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%~dp0app\data\plugins\" >nul 2>&1
    if not exist "%APPDATA%\AniCraft\plugins" mkdir "%APPDATA%\AniCraft\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%APPDATA%\AniCraft\plugins\" >nul 2>&1
)

:: Tim Python co san tren may (uu tien venv/python cuc bo, sau do toi PATH)
set "PY_EXE="
if exist "%~dp0python\pythonw.exe" set "PY_EXE=%~dp0python\pythonw.exe"
if not defined PY_EXE if exist "%~dp0.venv\Scripts\pythonw.exe" set "PY_EXE=%~dp0.venv\Scripts\pythonw.exe"
if not defined PY_EXE (
    for /f "delims=" %%I in ('where pythonw 2^>nul') do (
        if not defined PY_EXE set "PY_EXE=%%I"
    )
)
if not defined PY_EXE (
    for /f "delims=" %%I in ('where python 2^>nul') do (
        if not defined PY_EXE set "PY_EXE=%%I"
    )
)

start "" "%APP_EXE%" --control 9878
timeout /t 2 /nobreak >nul

if defined PY_EXE (
    start "" "%PY_EXE%" "%~dp0AniCraft_MovieTool.py"
) else (
    echo [!] Khong tim thay Python de mo bang TOOL_LM_PHIM.
    echo Ban van co the dung truc tiep plugin .wasm trong menu Commands ^> Plug-ins cua AniCraft,
    echo hoac chay CaiDat_va_Mo.bat de tu dong cai Python.
    pause
)
