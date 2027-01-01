# Bog'cha boshqaruv tizimi (Django)

Uch rol: **administrator**, **tarbiyachi**, **ota-ona**. Interfeys o'zbek tilida, pul birligi — so'm.

## Tez ishga tushirish

Python **3.12+** kerak. Birinchi ishga tushirishda paketlar uchun internet kerak bo'ladi.

- **Windows:** `start.bat` faylini ikki marta bosing.
- **Linux / macOS:** `sh start.sh`

So'ng brauzerda <http://127.0.0.1:8000> ni oching.

| Rol | Login | Parol (demo) |
|---|---|---|
| Administrator | `admin` | `Demo12345!` |
| Tarbiyachi | `teacher1` … `teacher3` | `Demo12345!` |
| Ota-ona | `parent1` … `parent24` | `Demo12345!` |

Demo parol faqat sinov uchun. Haqiqiy ishda demo ma'lumotsiz bo'sh bazadan boshlang.

## Qo'lda o'rnatish

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser     # administrator hisobi
python manage.py demo_data           # ixtiyoriy; faqat bo'sh bazaga (createsuperuser'siz)
python manage.py test tests          # avtotestlar
python manage.py runserver
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py test tests
python manage.py runserver
```

`demo_data` o'zi `admin` yaratadi, shuning uchun `createsuperuser` yoki `demo_data` dan birini tanlang.

## PostgreSQL

Baza va foydalanuvchini yarating, so'ng `.env` da:

```
DB_ENGINE=postgresql
DB_NAME=kindergarten
DB_USER=kindergarten
DB_PASSWORD=...
```

## Serverga joylash (Docker + Gunicorn + Nginx)

`.env` faylida kamida quyidagilarni belgilang:

```
SECRET_KEY=<uzun tasodifiy satr>
DB_PASSWORD=<kuchli parol>
ALLOWED_HOSTS=bogcha.example.uz
```

```bash
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

**HTTPS majburiy** (bolalar ma'lumoti): Nginx'ga sertifikat qo'shing yoki tashqi TLS proksi (Caddy, Cloudflare)
ortiga qo'ying, so'ng `.env` ga `HTTPS=True` va `CSRF_TRUSTED_ORIGINS=https://bogcha.example.uz` yozing.
Tashqi proksi ishlatsangiz, `deploy/proxy_params_app` dagi `X-Forwarded-Proto` ni `https` qilib qo'ying.

Har oy hisob yaratish (cron, har oyning 1-kuni):

```
0 6 1 * * cd /path/kindergarten_system && docker compose exec -T web python manage.py generate_invoices
```

Zaxira nusxa:

```bash
docker compose exec -T db pg_dump -U kindergarten kindergarten > backup.sql
docker compose cp web:/app/media ./media-backup
```

## Rollar va ruxsatlar

| Imkoniyat | Admin | Tarbiyachi | Ota-ona |
|---|---|---|---|
| Bolalar profili | hammasi, CRUD | o'z guruhi (faol) | o'z farzandi |
| Davomat | CRUD | o'z guruhi: belgilash/tahrirlash | ko'rish |
| Kundalik hisobot, media | ha | o'z guruhi | ko'rish |
| To'lovlar | to'liq | ruxsat berilsa, faqat ko'rish | o'z farzandi, ko'rish |
| Menyu, jadval | CRUD | ko'rish | ko'rish |
| E'lonlar | hammaga | o'z guruhiga | ko'rish |
| Xabarlar | hammaga | o'z guruhi ota-onalari, admin | farzandi tarbiyachisi, admin |

## Bajarilgan funksiyalar

- [x] Kirish/chiqish, parol o'zgartirish, noto'g'ri urinishlardan keyin vaqtincha bloklash
- [x] Uch xil panel, grafiklar (Chart.js), bildirishnomalar, so'nggi amallar
- [x] Bolalar, ota-onalar, tarbiyachilar, guruhlar (CRUD, qidiruv, filtr, sahifalash)
- [x] Davomat: keldi / kelmadi / kechikdi / erta ketdi, tarix, kunlik va oylik hisobot
- [x] To'lovlar: oylik hisoblar, qisman to'lov, qarzdorlik, bekor qilish, chop etiladigan kvitansiya
- [x] Kundalik hisobot, butun guruh uchun ovqat/uyqu qaydi, foto va video
- [x] Xabarlar (o'qildi belgisi), e'lonlar, haftalik menyu, dars jadvali
- [x] 7 turdagi hisobot, Excel va PDF eksport
- [x] REST API, Docker, avtotestlar, demo ma'lumot

## Tizimda yo'q (keyingi bosqich)

- [ ] Onlayn to'lov (Payme, Click): shartnoma va kalitlar kerak. Ulanish nuqtasi `payments/gateways.py` da.
      Hech qanday to'lov sun'iy ravishda "muvaffaqiyatli" qilinmaydi.
- [ ] SMS / Telegram / email bildirishnomalari (hozir tizim ichida)
- [ ] "Parolni unutdim" (administrator yangi parol qo'yadi)
- [ ] Rus va ingliz tillari

## API

Sessiya orqali autentifikatsiya; har kim faqat o'ziga ruxsat etilgan ma'lumotni oladi.

`/api/children/`, `/api/attendance/` (admin va tarbiyachi yoza oladi), `/api/daily-reports/`,
`/api/invoices/`, `/api/meals/`, `/api/notifications/` (`POST {id}/read/`)

## Tuzilma

```
config/        sozlamalar, URL, API
core/          ruxsatlar (access.py), umumiy CRUD, panellar, demo_data
accounts/ children/ parents/ teachers/ groups/ attendance/
payments/ reports/ messaging/ meals/ notifications/
templates/ static/ tests/ deploy/
```

Yuklangan fayllar `media/` da saqlanadi va ochiq havola orqali berilmaydi: har so'rovda ruxsat tekshiriladi.
