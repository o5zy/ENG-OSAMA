@echo off
cd /d "%~dp0"
echo ENG OSAMA - Optional offline translation setup
echo Internet is required for language models and libraries. Large downloads may be needed.
py -3.12 --version >nul 2>&1
if errorlevel 1 goto fail
py -3.12 -m venv .translation-venv
if errorlevel 1 goto fail
".translation-venv\Scripts\python.exe" -m pip install -r requirements_translation.txt
if errorlevel 1 goto fail
".translation-venv\Scripts\python.exe" setup_translation.py
if errorlevel 1 goto fail
echo Translation installed. Run Start.bat.
pause
exit /b 0
:fail
echo Translation setup failed. The library and glossary still work.
pause
exit /b 1
