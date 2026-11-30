@echo off
cd /d "%~dp0"
echo ==========================================
echo       MediCare - Patient and Admin Portal
echo ==========================================
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10+ and enable Add Python to PATH.
  pause
  exit /b 1
)
if not exist "venv\Scripts\python.exe" (
  echo Creating virtual environment...
  python -m venv venv
  if errorlevel 1 goto failed
)
echo Installing / checking required packages...
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Starting MediCare...
"venv\Scripts\python.exe" app.py
goto end
:failed
echo.
echo Setup failed. Check your internet connection and Python installation.
pause
:end
