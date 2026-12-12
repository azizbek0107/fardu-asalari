# Yakuniy hisobot

AsalAri Pro — asalarichilik fermasi uchun boshqaruv tizimi. SportZal Pro loyihasining fayl tuzilmasi
asosida qurilgan: umumiy infratuzilma (auth, rollar, audit, to'lov jurnali, hisobot, Docker, CI, backup)
saqlangan, sport zalga xos modullar asalarichilik modullari bilan almashtirilgan.

## Natija

| Qism | Holat |
|---|---|
| Backend | 18 router, 32 jadval, bitta migration; `ruff` va `mypy` toza |
| Backend testlari | 236 ta, haqiqiy PostgreSQL'da — hammasi o'tadi |
| Frontend | 16 sahifa; `eslint` toza; production build |
| Frontend testlari | 53 ta Vitest — hammasi o'tadi |
| E2E | 16 ta Playwright testi (ish kuni ssenariysi, 16 sahifa x 3 ekran, WCAG A/AA ikki rejimda, parolni tiklash) — hammasi o'tadi |
| Sayt | mahsulot katalogi va buyurtma formasi, CRM API'dan |
| Performance | [PERFORMANCE.md](PERFORMANCE.md) |

## Testlar qo'riqlaydigan asosiy qoidalar
- Davolash muddati tugamagan uyadan (va uyasiz hosilda — shu pasekadan) asal olinmaydi.
- Orqa sana bilan yozilgan ko'rik uyaning yangiroq holatini o'zgartirmaydi; ko'rik bekor qilinsa holat oldingi ko'rikdan tiklanadi.
- Hosil va sotuv ombor qoldig'ini bitta jurnal orqali o'zgartiradi; qoldiq manfiy bo'lmaydi; parallel sotuvlar ortiqcha sotmaydi.
- Sotilgan hosilni bekor qilib bo'lmaydi; to'langan sotuv avval to'lov qaytarilgandan keyin bekor qilinadi.
- Nasiya faqat tanlangan mijozga, "nasiya yopiq" mijozga berilmaydi; ulgurji mijozga ulgurji narx.
- Chegirma va narxni pasaytirish faqat `sales.discount` ruxsati bilan.
- Bir xil `Idempotency-Key` bilan sotuv/to'lov bir marta bajariladi.
- Pasekaga bog'langan xodim boshqa paseka uyalari, to'lovlari va sotuvlarini ko'rmaydi.
- To'lov, audit va ombor jurnallarini DB o'zi o'zgartirishga yo'l qo'ymaydi.

## Ma'lum cheklovlar
- Mahsulot qoldig'i butun ferma uchun bitta (paseka bo'yicha alohida ombor yo'q).
- Uyani boshqa pasekaga ko'chirish tarixi alohida jadvalda saqlanmaydi (audit jurnalida bor).
- Ona ari almashtirish va oilani bo'lish (otvodka) alohida amal sifatida yo'q — yangi uya qo'shiladi.
- Sayt va interfeysdagi rasmlar internetdan olingan namunalar: ommaga chiqarishdan oldin almashtiring ([frontend/public/photos/README.md](../frontend/public/photos/README.md)).
- Docker rejimi va backup/restore skriptlari SportZal'dan o'zgarishsiz olingan; AsalAri bilan alohida sinalmagan.
- SportZal'dagi eski SQLite importi, Flutter va Android mijoz ilovasi ko'chirilmagan (sport zalga xos edi).

Keyingi qadamlar: [ROADMAP.md](ROADMAP.md).
