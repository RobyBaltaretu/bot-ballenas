@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist .venv\Scriptsctivate.bat (echo Ejecuta antes INICIAR.bat & pause & exit /b 1)
call .venv\Scriptsctivate.bat
rem CP-A11: manda un aviso de prueba por Telegram (si TELEGRAM_TOKEN y TELEGRAM_CHAT_ID estan en .env).
python desplieguevisos.py "Prueba de avisos del bot de ballenas: si lees esto, Telegram funciona."
echo.
echo Si no ha llegado nada a Telegram, revisa TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en .env (ver ACCIONES_ROBERTO.md).
pause
