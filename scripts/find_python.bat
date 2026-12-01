@echo off
:: Tim Python that co ho tro tkinter (bo qua file gia Microsoft\WindowsApps).
:: Gan ket qua vao bien PY_EXE (console) va PY_GUI (khong cua so console).
set "PY_EXE="
set "PY_GUI="

set "ROOT_DIR=%~dp0.."
call :check_py "%ROOT_DIR%\python\python.exe" && goto :found
call :check_py "%ROOT_DIR%\.venv\Scripts\python.exe" && goto :found

for /f "delims=" %%I in ('where python 2^>nul') do (
    echo "%%I" | findstr /I /C:"WindowsApps" >nul
    if errorlevel 1 (
        call :check_py "%%~I" && goto :found
    )
)

where py >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do (
        call :check_py "%%~I" && goto :found
    )
)

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    call :check_py "%%~D\python.exe" && goto :found
)
for /d %%D in ("%ProgramFiles%\Python3*") do (
    call :check_py "%%~D\python.exe" && goto :found
)
for /d %%D in ("C:\Python3*") do (
    call :check_py "%%~D\python.exe" && goto :found
)
exit /b 1

:found
for %%F in ("%PY_EXE%") do (
    if exist "%%~dpFpythonw.exe" (
        set "PY_GUI=%%~dpFpythonw.exe"
    ) else (
        set "PY_GUI=%PY_EXE%"
    )
)
exit /b 0

:check_py
if "%~1"=="" exit /b 1
if not exist "%~1" exit /b 1
"%~1" -c "import tkinter" >nul 2>&1
if errorlevel 1 exit /b 1
set "PY_EXE=%~1"
exit /b 0
