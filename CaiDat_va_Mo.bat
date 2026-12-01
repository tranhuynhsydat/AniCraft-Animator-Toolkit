@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ==================================================
echo   CAI DAT PORTABLE: ANICRAFT + TOOL_LM_PHIM + WASM
echo ==================================================
echo.

if not exist "%~dp0app\anicraft.exe" (
    echo [1/4] Dang tai AniCraft Portable moi nhat...
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_anicraft.ps1"
    if errorlevel 1 (
        echo [LOI] Khong tai duoc AniCraft. Kiem tra mang roi thu lai!
        pause
        exit /b 1
    )
) else (
    echo [1/4] Da co app\anicraft.exe. Bo qua tai lai ^(muon cap nhat chay CapNhat_AniCraft.bat^).
)

echo [2/4] Dang cai dat plugin .wasm vao AniCraft...
if exist "%~dp0plugins\*.wasm" (
    if not exist "%~dp0app\data\plugins" mkdir "%~dp0app\data\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%~dp0app\data\plugins\" >nul
    if not exist "%APPDATA%\AniCraft\plugins" mkdir "%APPDATA%\AniCraft\plugins"
    copy /Y "%~dp0plugins\*.wasm" "%APPDATA%\AniCraft\plugins\" >nul
    echo       Da cai xong plugins\*.wasm!
)

echo [3/4] Kiem tra Python + tkinter ^(de mo bang TOOL_LM_PHIM 12 tab^)...
call "%~dp0scripts\find_python.bat"
if errorlevel 1 (
    echo       Chua co Python hop le ^(hoac thieu tkinter^). Dang thu cai Python 3.12 qua winget...
    where winget >nul 2>&1
    if errorlevel 1 (
        echo [!] May khong co winget. Hay cai Python 3.12+ tu python.org ^(nho tich "Add python.exe to PATH" va "tcl/tk"^).
    ) else (
        winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
        call "%~dp0scripts\find_python.bat"
    )
) else (
    echo       Python OK: %PY_EXE%
)

echo [4/4] Tao shortcut Desktop va khoi chay AniCraft...
call "%~dp0Tao_Shortcut_Desktop.bat" >nul 2>&1
call "%~dp0Mo_AniCraft_Tool.bat"
