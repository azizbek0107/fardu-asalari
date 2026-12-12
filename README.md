# AsalAri Pro

Asalarichilik fermasini boshqarish tizimi: ari oilalari (uyalar), ko'rik va davolash, hosil, ombor,
mahsulot va narxlar, mijozlar, nasiya sotuv, to'lovlar, xarajat, xodimlar va hisobotlar.

Tuzilma SportZal Pro loyihasi bilan bir xil (FastAPI + PostgreSQL + React); biznes qismi
asalarichilik uchun yozilgan. Nima olingani va nima o'zgargani: [docs/PROJECT_AUDIT.md](docs/PROJECT_AUDIT.md).

| Papka | Nima |
|---|---|
| `backend/` | FastAPI, SQLAlchemy 2, PostgreSQL 17, Alembic |
| `frontend/` | React 19, JavaScript (JSX), Vite, Tailwind |
| `site/` | fermaning ommaviy sayti: mahsulotlar va buyurtma formasi |
| `infrastructure/`, `docker-compose.yml` | Nginx, konteynerlar |
| `scripts/` | backup, restore, lokal PostgreSQL va xizmatlar |
| `mobile/asalari-android/` | Android ilovasi `AsalAri.apk` (USB orqali kompyuterdagi CRM'ga ulanadi); qurish va telefonga o'rnatish: `npm run apk` |
| `desktop/` | Windows ilovasi `AsalAri.exe` (WinForms + WebView2, brauzersiz oyna); qurish: `desktop/build.ps1` |
| `docs/` | arxitektura, deployment, xavfsizlik, hisobot |

## Asosiy imkoniyatlar

- **Ari oilalari**: uya raqami, paseka, uya turi, zot, ona ari yili, kuchi (1–10), holati (faol, onasiz, sotilgan, nobud...), QR yorliq.
- **Ko'rik**: ona ari va tuxum, qurtli/asalli ramkalar, ona ari kataklari, kasallik, berilgan oziqa, keyingi ish. Ko'rigi kechikkan va kuchsiz oilalar ro'yxati.
- **Davolash**: bir yoki butun paseka uyalarini davolash; kutish muddati tugaguncha shu uyadan **asal olish tizim tomonidan taqiqlanadi**.
- **Hosil**: uyadan yoki pasekadan, namlik bilan; avtomatik omborga kirim; eng sermahsul oilalar.
- **Savdo**: chakana va ulgurji narx, chegirma (ruxsat bilan), nasiya, chek; ombordan avtomatik chiqim.
- **Bildirishnomalar**: ko'rik kechikdi, onasiz oila, xavfli kasallik, davolash tugadi, nasiya qarzi, kam qoldiq, saytdan buyurtma.
- **Hisobotlar**: tushum/xarajat/foyda, hosil va sotilgan kg, paseka unumdorligi (1 oilaga kg), CSV.
- **Rollar**: Bosh administrator, Administrator, Menejer, Asalarichi, Sotuvchi/kassir, Buxgalter (+ o'zingizning rollaringiz).

## Docker bilan ishga tushirish

```bash
cp .env.example .env            # POSTGRES_PASSWORD va JWT_SECRET ni to'ldiring
docker compose up -d --build
docker compose run --rm api python -m app.cli create-admin admin
```

HTTPS talab qilinadi (`COOKIE_SECURE=true`). To'liq tartib: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Lokal ishlab chiqish

Kerak: Python 3.12, Node 24, PostgreSQL 17.

```bash
bash scripts/dev-postgres.sh start        # portativ PostgreSQL, port 5440

cd backend
python -m venv .venv && . .venv/Scripts/activate    # Linux: .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env                   # DATABASE_URL, JWT_SECRET, COOKIE_SECURE=false
alembic upgrade head
python -m app.cli seed
python -m app.cli create-admin admin
uvicorn app.main:app --reload --port 8020

cd frontend                               # ikkinchi terminal
npm ci
npm run dev                               # http://127.0.0.1:5190
```

Fon ishlar (ko'rik muddati, davolash, nasiya, kam qoldiq bildirishnomalari): `python -m app.worker`.

Windows'da baza, API va worker'ni bitta buyruq bilan boshqarish (`start` / `stop` / `status`, loglar `%USERPROFILE%\.asalari\logs` da):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev-services.ps1 status
```

Bu kompyuterda PostgreSQL SportZal Pro bilan umumiy (port 5440, `~\.sportzal`), lekin AsalAri o'zining
`asalari` roli va `asalari_dev` / `asalari_test` / `asalari_e2e` bazalaridan foydalanadi. Portlar ham
alohida: API 8020, frontend 5190, sayt 5191 — ikkala loyiha bir vaqtda ishlay oladi.

## Ommaviy sayt

```bash
npm run sayt                              # http://127.0.0.1:5191
```

Batafsil: [site/README.md](site/README.md).

## Tekshirish

```bash
cd backend  && ruff check . && mypy && pytest
cd frontend && npm run lint && npm test && npm run build && npm run e2e
```

## Hujjatlar
[Arxitektura](docs/ARCHITECTURE.md) | [Baza](docs/DATABASE_ARCHITECTURE.md) | [Funksiyalar](docs/FEATURE_INVENTORY.md) | [API](docs/API_ARCHITECTURE.md) | [Testlar](docs/TESTING.md) | [Xavfsizlik](docs/SECURITY.md) | [Performance](docs/PERFORMANCE.md) | [Deployment](docs/DEPLOYMENT.md) | [Backup](docs/BACKUP.md) | [Muammolar](docs/TROUBLESHOOTING.md) | [Yakuniy hisobot](docs/FINAL_REPORT.md)

Ishlayotgan serverda API hujjati: `/api/docs` (`DOCS_ENABLED=true` bo'lsa).
