@echo off
cd /d "%~dp0"
echo Iniciando StudioSmart en http://127.0.0.1:8000 ...
echo Panel de administracion: http://127.0.0.1:8000/admin
start "" http://127.0.0.1:8000
python -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
