# Ferma sayti

Asal fermasining reklama sayti: paseka haqida, mahsulotlar va narxlar, "Buyurtma berish" formasi.

```
npm run sayt        # http://127.0.0.1:5191 (CRM API 8020-portda ishlab turishi kerak)
```

## Ma'lumot qayerdan keladi

| Saytda | Qayerda o'zgartiriladi |
|---|---|
| Ferma nomi, telefon, manzil | CRM → Sozlamalar |
| Mahsulotlar va narxlar | CRM → Mahsulot va narxlar ("Saytda ko'rsatish" belgilanganlari) |
| Pasekalar va oilalar soni | CRM → Pasekalar, Ari oilalari |
| Ish vaqti, Telegram | `site/site.config.js` |
| Rasmlar | `frontend/public/photos/` (CRM bilan umumiy) |

Ombordagi aniq qoldiq, ulgurji narx va boshqa ichki ma'lumotlar saytga chiqmaydi — faqat "sotuvda bor / tugagan".

Forma `POST /api/v1/public/order-requests` ga yuboriladi va CRM'da "Saytdan buyurtma" bildirishnomasi
bo'lib chiqadi (bir telefon raqamdan kuniga bitta; bir manzildan soatiga 5 tadan ko'p emas).

## Internetga chiqarishdan oldin

- `frontend/public/photos/` dagi rasmlar internetdan olingan namunalar: ularni o'z pasekangiz rasmlari
  yoki litsenziyali rasmlar bilan almashtiring.
- `site.config.js` dagi ish vaqtini to'g'rilang.
- Nginx orqasida `TRUST_PROXY_HEADERS=true` qiling, aks holda so'rovlar cheklovi barcha tashrif
  buyuruvchilarni bitta manzil deb hisoblaydi.
