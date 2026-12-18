@echo off
setlocal
cd /d "%~dp0"
title VerifAI - Local media analysis
if not exist ".venv\Scripts\python.exe" (
  echo Setting up VerifAI. Python 3.13 for Windows is required.
  py -3.13 -m venv .venv
  if errorlevel 1 goto setupError
  echo pending>".venv\setup-pending"
)
if exist ".venv\setup-pending" (
  echo Installing dependencies. Keep this window open until setup finishes.
  ".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
  if errorlevel 1 goto setupError
  del ".venv\setup-pending"
)
".venv\Scripts\python.exe" launch.py
if errorlevel 1 pause
exit /b
:setupError
echo Setup failed. Check Python 3.13, the Python launcher and your internet connection.
pause
exit /b 1