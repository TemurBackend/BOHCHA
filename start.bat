@echo off
rem Lokal ishga tushirish (Windows): start.bat faylini ikki marta bosing
cd /d "%~dp0"
if not exist .venv python -m venv .venv
if errorlevel 1 goto error
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
if errorlevel 1 goto error
if not exist .env copy .env.example .env
python manage.py migrate
if errorlevel 1 goto error
python manage.py demo_data
echo Brauzerda oching: http://127.0.0.1:8000
python manage.py runserver
pause
exit /b 0
:error
echo Xatolik yuz berdi. Python 3.12+ o'rnatilganini va internetni tekshiring.
pause
