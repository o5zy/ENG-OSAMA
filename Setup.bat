@echo off
cd /d "%~dp0"
py -3.12 --version >nul 2>&1
if errorlevel 1 (
 echo Install Python 3.12 first, then run Setup.bat again.
 pause
 exit /b 1
)
py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" configure.py
if errorlevel 1 goto fail
echo Setup successful. Run Start.bat.
pause
exit /b 0
:fail
echo Setup failed. Read the error above.
pause
exit /b 1
