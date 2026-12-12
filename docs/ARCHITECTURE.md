# Arxitektura

Modular Monolith: bitta FastAPI ilovasi, bitta PostgreSQL, bitta React SPA va bitta fon worker.
Tuzilma SportZal Pro loyihasidan olingan; biznes modullari asalarichilik fermasi uchun yangidan yozilgan.

```
Brauzer (React SPA) --HTTPS--> Nginx --/api--> FastAPI --> PostgreSQL
                                 |                            ^
                                 +-- statik fayllar   Worker -+
```

## Papkalar
- `backend/` - API, migration, testlar (`pyproject.toml`)
- `frontend/` - SPA (`package.json`)
- `site/` - fermaning ommaviy sayti (mahsulotlar, buyurtma formasi)
- `infrastructure/` - Nginx konfiguratsiyasi
- `scripts/` - backup/restore va lokal dev skriptlari
- `desktop/` - Windows ilovasi `AsalAri.exe`: WinForms oynasi ichida Microsoft WebView2 (manzil satri va brauzer menyulari yo'q); baza, server va saytni o'zi ishga tushiradi

## Asosiy qarorlar
| Qaror | Sabab |
|---|---|
| Sinxron SQLAlchemy | Bitta ferma yuklamasi uchun yetarli; tranzaksiya va lock kodi soddaroq |
| Redis/Celery yo'q | Brute-force himoyasi va fon ishlar uchun PostgreSQL yetarli |
| Qarz `sales.paid_amount` da | Qarz so'rovlari tez; to'lov bilan bitta tranzaksiyada yangilanadi |
| `payments` va `product_movements` o'zgarmas | DB trigger UPDATE/DELETE ni taqiqlaydi; qaytarish va bekor qilish alohida yozuv |
| Qoldiq faqat `products/stock.py` orqali | Hosil, sotuv, bekor qilish, inventarizatsiya bitta joyda; qoldiq manfiy bo'lmaydi |
| Ko'rik va davolash bekor qilinadi, o'chirilmaydi | Oila tarixi to'liq qoladi |
| Vaqt UTC, "bugun" ferma zonasida | `FARM_TIMEZONE`, standart `Asia/Tashkent` |

## Modullar aloqasi
- `hives` — ari oilalari (uya), QR yorliq, holat (faol, onasiz, sotilgan, nobud...)
- `inspections` — ko'rik va davolash; ko'rik uyaning kuchi va oxirgi ko'rik sanasini yangilaydi
- `harvests` -> `hives`, `inspections` (davolash muddati), `products/stock` (omborga kirim)
- `sales` -> `customers`, `products/stock` (chiqim), `payments/ledger` (boshlang'ich to'lov)
- `payments` -> `sales` (qarzni kamaytiradi)
- `notifications` -> `hives`, `inspections`, `sales`; `reports` faqat o'qiydi
- `inventory` — ferma jihozlari va sarf materiallari (ramka, mum asos, shakar, dori, banka); sotiladigan mahsulot emas
- Hammasi `core`, `shared`, `modules/audit` dan foydalanadi

Paseka doirasi: mijoz va mahsulot (ombor qoldig'i) butun ferma uchun umumiy; uya, ko'rik, davolash, hosil, sotuv, to'lov, xarajat, ombor va xodimlar pasekaga bog'langan. `users.branch_id` berilgan xodim faqat o'z pasekasini ko'radi. (Kodda paseka tarixiy sabab bilan `branch` deb nomlangan.)

## Asosiy biznes qoidalari
- Davolash yozuvida `withdrawal_until` sanasigacha shu uyadan — va umumiy (uyasiz) hosilda shu pasekadan — asal olinmaydi.
- Bir nechta uyani bitta formada davolash mumkin (varroatozga qarshi butun paseka).
- Nasiyaga sotish uchun mijoz tanlanishi shart; "nasiya yopiq" mijozga va sozlamada o'chirilgan bo'lsa nasiya berilmaydi.
- Ulgurji / do'kon mijozlariga mahsulotning ulgurji narxi qo'llanadi. Narxni pasaytirish va chegirma `sales.discount` ruxsati bilan.
- To'langan sotuvni bekor qilishdan oldin to'lov qaytariladi; bekor qilinganda mahsulot omborga qaytadi.
