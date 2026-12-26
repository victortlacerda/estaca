@echo off
rem Arraste um caso .json ou o JSON baixado da interface: monta e calcula sem perguntar.
cd /d "%~dp0.."
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
if "%~1"=="" (echo Arraste um .json sobre este arquivo. & pause & exit /b)
%PY% programa_plaxis3d.py --caso "%~1" --sim
pause
