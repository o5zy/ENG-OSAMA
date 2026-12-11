@echo off
cd /d "%~dp0"
echo ENG OSAMA - File conversion setup
py -3.12 --version >nul 2>&1
if errorlevel 1 goto fail
py -3.12 -m venv .conversion-venv
if errorlevel 1 goto fail
".conversion-venv\Scripts\python.exe" -m pip install -r requirements_conversion.txt
if errorlevel 1 goto fail
echo {"op":"status"}|".conversion-venv\Scripts\python.exe" conversion_worker.py
if errorlevel 1 goto fail
echo CORE CONVERSION READY. LibreOffice and Tesseract are optional separate installations.
pause
exit /b 0
:fail
echo Conversion setup failed. Existing bot functions still work.
pause
exit /b 1
