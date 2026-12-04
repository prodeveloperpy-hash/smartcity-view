@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Smart City View

echo.
echo Smart City View
echo First start installs Python libraries. Keep this window open.
echo.

set "PYTHON="
where py >nul 2>&1 && set "PYTHON=py -3"
if not defined PYTHON (
  where python >nul 2>&1 && set "PYTHON=python"
)
if not defined PYTHON (
  if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    set "PYTHON=%LocalAppData%\Programs\Python\Python312\python.exe"
  )
)
if not defined PYTHON (
  echo Python was not found. Installing Python 3.12...
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
  if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    set "PYTHON=%LocalAppData%\Programs\Python\Python312\python.exe"
  ) else (
    echo.
    echo Install Python 3.12 from https://www.python.org/downloads/
    echo Tick "Add python.exe to PATH", then run this file again.
    pause
    exit /b 1
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating the local Python environment...
  call %PYTHON% -m venv .venv
  if errorlevel 1 (
    echo Could not create the environment.
    pause
    exit /b 1
  )
)

echo Installing libraries...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Library install failed. Check the internet connection and run this file again.
  pause
  exit /b 1
)

echo.
echo Opening http://127.0.0.1:5000
echo Close this window to stop the site.
echo.
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:5000/"
".venv\Scripts\python.exe" app.py
echo.
echo The site stopped.
pause
