@echo off
cd /d "%~dp0"
set PYCMD=python
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 set PYCMD=py -3
%PYCMD% "data\galiaf\server\server.py"
if errorlevel 1 (
  echo [Galiaf] Python not found. Run init.bat again or install Python 3.10+ from python.org.
  pause
)
