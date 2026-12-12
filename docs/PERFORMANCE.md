# Performance

Usul: `backend/scripts/benchmark.py` (har endpoint 9 marta, mediana). U `_perf` bilan tugaydigan bazani tozalab, sintetik ma'lumot yozadi: N mijoz (standart 20 000), har biriga 3 ta sotuv va to'lov, N/20 uya va har biriga 20 ta ko'rik.

```bash
DATABASE_URL=postgresql://asalari:...@127.0.0.1:5440/asalari_perf python scripts/benchmark.py 20000
```

Indekslar: `hives(branch_id, status)`, `inspections(hive_id, inspected_on)`, `treatments(hive_id, withdrawal_until)`, `harvests(branch_id, harvested_on)`, `sales(branch_id, sold_on)`, qisman `ix_sales_debt`, `product_movements(product_id, created_at)`, mijozlar uchun trigram (ism, telefon).

N+1 yo'qligi: ro'yxatlar `joinedload`/`selectinload` bilan, mijoz qarzi va xaridlari bitta so'rovda (correlated subquery).

Frontend: sahifalar lazy; diagrammalar faqat kerak sahifada yuklanadi.

## O'lchov (2026-12-08)

Baza: 20 000 mijoz, 60 000 sotuv, 60 000 to'lov, 1 000 uya, 20 000 ko'rik. Windows ish kompyuteri, sozlanmagan PostgreSQL 17, bitta klient, `TestClient` (tarmoqsiz).

| Endpoint | Mediana, ms |
|---|---|
| `/dashboard` | 40 |
| `/hives`, `/hives?attention=OVERDUE` | 33, 26 |
| `/hives/summary` | 37 |
| `/inspections` | 45 |
| `/customers` | 35 |
| `/customers?search=karimov` | 59 |
| `/customers?has_debt=true&sort=-debt` | 62 |
| `/customers?page=900` | 793 |
| `/sales` | 186 |
| `/payments` | 43 |
| `/reports/financial` (1 yil) | 203 |
| `/reports/production` (1 yil) | 493 |
| `/notifications/reminders` | 105 |

Ma'lum chegara: mijozlar ro'yxatining juda uzoq sahifalari (900-sahifa) offset tufayli sekin; amalda qidiruv va filtr ishlatiladi. Kerak bo'lsa keyset pagination qo'shiladi.
