# Deployment

**Tekin variant: Oracle Cloud "Always Free"** — qadamma-qadam qo'llanma va skriptlar: [deploy/oracle/README.md](../deploy/oracle/README.md) (bitta buyruq bilan yuklash, Caddy orqali bepul HTTPS, har kungi backup).

Quyida — istalgan Linux serverga qo'lda joylash.

Server: Linux, Docker Engine + Compose plugin, 2 GB RAM, domen va TLS sertifikat.

1. `git clone`, so'ng `cp .env.example .env`; `POSTGRES_PASSWORD`, `JWT_SECRET` ni yarating, `ENVIRONMENT=production`, `DOCS_ENABLED=false`.
2. `docker compose up -d --build`. `migrate` servisi sxema va ma'lumotnomalarni tayyorlaydi, keyin `api`, `worker`, `web` ishga tushadi.
3. `docker compose run --rm api python -m app.cli create-admin admin` (parol so'raladi).
4. TLS: `web` 8080 portda HTTP beradi. Oldiga TLS tugatuvchi proksi qo'ying (Caddy, Nginx + certbot yoki Cloudflare Tunnel) va `WEB_PORT` ni faqat `127.0.0.1:8080` ga bog'lang (`WEB_PORT=127.0.0.1:8080`). `infrastructure/nginx/default.conf` dagi `set_real_ip_from` izohini sozlang.
5. Tekshirish: `curl https://domen/health` -> `{"status":"ok"}`.
6. Backup'ni cron'ga qo'ying: [BACKUP.md](BACKUP.md).

Yangilash: `scripts/backup.sh`, `git pull`, `docker compose up -d --build`.
Orqaga qaytarish: oldingi commit, zarur bo'lsa `docker compose run --rm api alembic downgrade -1`.

## Muhit o'zgaruvchilari

| Nomi | Standart | Izoh |
|---|---|---|
| `ENVIRONMENT` | development | production'da `COOKIE_SECURE=true` majburiy |
| `DATABASE_URL` | - | majburiy (compose o'zi yasaydi) |
| `JWT_SECRET` | - | majburiy, kamida 32 belgi |
| `ACCESS_TOKEN_MINUTES` / `REFRESH_TOKEN_DAYS` | 15 / 14 | |
| `COOKIE_SECURE` | true | lokal http uchun false |
| `CORS_ORIGINS` | [] | SPA boshqa domenda bo'lsa |
| `TRUST_PROXY_HEADERS` | false | faqat o'z proksimiz orqasida true |
| `LOGIN_MAX_FAILURES_PER_ACCOUNT` / `_PER_IP` / `LOGIN_WINDOW_MINUTES` | 5 / 30 / 15 | |
| `DOCS_ENABLED`, `LOG_LEVEL`, `LOG_JSON` | true, INFO, true | |
| `FARM_TIMEZONE` | Asia/Tashkent | kun chegarasi |
| `UPLOAD_DIR`, `MAX_PHOTO_BYTES` | var/uploads, 5 MB | |
| `EMAIL_BACKEND` | disabled | `smtp` bo'lsa "Parolni unutdingizmi?" emailga kod yuboradi; `file` faqat lokal uchun |
| `EMAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_SSL` | - | pochta serveri (Gmail: ilova paroli) |
| `RESET_CODE_MINUTES` | 15 | kod amal qilish muddati |
| `VITE_API_BASE_URL` | bo'sh | frontend build vaqtida |

## Uya QR yorliqlari
Har bir uya profilida QR yorliq bor ("Chop etish"). Yorliqni qutiga yopishtiring: telefon kamerasi bilan o'qilgan kod `GET /api/v1/hives/scan/{kod}` orqali uyani ochadi. Kod yo'qolsa yoki ko'chirilsa, `POST /hives/{id}/rotate-qr` bilan almashtiriladi; qutiga yozilgan raqam (masalan A-017) bilan ham qidirish mumkin.
