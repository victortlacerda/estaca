@echo off
rem Abre o programa de estacas no PLAXIS 3D (interface no navegador).
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
title Estacas - PLAXIS 3D (deixe esta janela aberta)
%PY% programa_plaxis3d.py %*
if errorlevel 1 pause
