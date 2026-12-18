@echo off
cd /d "%~dp0\..\..\.."
if exist "..\venv24q\Scripts\python.exe" (set PY=..\venv24q\Scripts\python.exe) else (set PY=python)
%PY% research\fase24\excelencia_24t\assistente_24t.py %*
pause
