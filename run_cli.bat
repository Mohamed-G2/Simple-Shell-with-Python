@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="
set "PYTHON_ARGS="

where py >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_EXE=py"
    set "PYTHON_ARGS=-3"
)

if not defined PYTHON_EXE (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    )
)

if not defined PYTHON_EXE (
    where python >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON_EXE=python"
    )
)

if not defined PYTHON_EXE (
    echo [ERROR] Python 3 was not found. Please install Python 3.10+ and try again.
    pause
    exit /b 1
)

if "%~1"=="" (
    echo Tip: Run "run_cli.bat --trace" to display Lexer/Parser traces for every command.
    echo.
)

"%PYTHON_EXE%" %PYTHON_ARGS% cli.py %*
if errorlevel 1 (
    echo.
    echo [ERROR] CLI exited with an error.
    pause
)
endlocal
