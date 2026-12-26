@echo off
rem Fluxo completo com um PLAXIS falso (nao precisa do PLAXIS).
cd /d "%~dp0.."
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
%PY% testes_plaxis3d\teste_fluxo_falso.py
%PY% testes_plaxis3d\teste_conexao.py
%PY% testes_plaxis3d\teste_leitura.py
%PY% testes_plaxis3d\teste_app_local.py
pause
