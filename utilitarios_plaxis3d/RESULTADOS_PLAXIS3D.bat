@echo off
rem Le o Output do caso mais recente (ou arraste a pasta do caso).
cd /d "%~dp0.."
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
if "%~1"=="" (%PY% programa_plaxis3d.py --resultados) else (%PY% programa_plaxis3d.py --resultados --pasta "%~1")
pause
