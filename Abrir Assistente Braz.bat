@echo off
chcp 65001 >nul
setlocal
set "BASE=%USERPROFILE%\.assistente-braz"
set "PY=%BASE%\venv\Scripts"
if exist "%BASE%\pronto-3.txt" goto abrir

echo Preparando o Assistente Braz. So acontece na primeira vez...
py -3 -m venv "%BASE%\venv" || goto erro
"%PY%\python.exe" -m pip install --disable-pip-version-check -q -r "%~dp0requirements.txt" || goto erro
echo ok> "%BASE%\pronto-3.txt"

:abrir
start "" "%PY%\pythonw.exe" "%~dp0braz.py"
exit /b 0

:erro
echo.
echo Nao foi possivel preparar o aplicativo. Verifique a internet e se o Python 3 esta instalado.
pause
exit /b 1
