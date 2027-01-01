#!/usr/bin/env sh
# Lokal ishga tushirish (Linux / macOS):  sh start.sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
python manage.py migrate
python manage.py demo_data || echo "Demo ma'lumot o'tkazib yuborildi."
echo "Brauzerda oching: http://127.0.0.1:8000"
python manage.py runserver
