@echo off
rem Atalho do GoldenTest (funciona com dois cliques e no PowerShell, sem depender da politica de scripts).
rem   goldentest.bat                       abre a interface
rem   goldentest.bat comparar figma.png app.png --abrir
rem   goldentest.bat lote pasta_com_pares
rem Usa o Python de GOLDENTEST_PYTHON, senao E:\GoldenTest_local\.venv, senao o "python" do PATH.
setlocal
set "PY=%GOLDENTEST_PYTHON%"
if not defined PY set "PY=E:\GoldenTest_local\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "PYTHONIOENCODING=utf-8"
set "PYTHONPATH=%~dp0"
"%PY%" -W ignore -m goldentest %*
exit /b %ERRORLEVEL%
