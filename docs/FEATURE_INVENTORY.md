# Funksiyalar inventari

Barcha yo'llar `/api/v1` prefiksi bilan. Ruxsatlar: `app/core/permissions.py`.

| Bo'lim | Imkoniyat | Endpoint |
|---|---|---|
| Ari oilalari | Ro'yxat, qidiruv, holat va "e'tibor" filtrlari (ko'rik kechikkan, kuchsiz, davolanmoqda, qari ona ari) | `GET /hives` |
| | Qisqa ro'yxat (tanlash uchun), umumiy hisob | `GET /hives/refs`, `GET /hives/summary` |
| | Qo'shish, tahrirlash, holat (sotilgan, nobud, to'dalanib ketgan...), arxivlash | `POST /hives`, `PATCH`, `POST /hives/{id}/status`, `DELETE` |
| | QR yorliq, QR yoki raqam bo'yicha topish, QR almashtirish | `GET /hives/{id}/qr.svg`, `GET /hives/scan/{kod}`, `POST /hives/{id}/rotate-qr` |
| Ko'rik | Ko'rik yozish (ona ari, tuxum, ramkalar, kuch, kasallik, oziqa), bekor qilish | `GET/POST /inspections`, `POST /inspections/{id}/void` |
| Davolash | Bir yoki bir nechta uyani davolash, kutish muddati, bekor qilish | `GET/POST /treatments`, `POST /treatments/{id}/void` |
| Hosil | Uyadan yoki butun pasekadan hosil, namlik, bekor qilish, jami va eng sermahsul oilalar | `GET/POST /harvests`, `GET /harvests/totals`, `POST /harvests/{id}/void` |
| Mahsulotlar | Asal turlari, chakana/ulgurji narx, qoldiq, inventarizatsiya, harakatlar tarixi | `/products`, `POST /products/{id}/stock`, `GET /products/{id}/movements` |
| Mijozlar | Ro'yxat, qidiruv, qarzdorlar, xarid summasi; qo'shish, tahrirlash, o'chirish | `/customers`, `GET /customers/lookup` |
| Sotuv | Savat, ulgurji narx, chegirma, nasiya, boshlang'ich to'lov, bekor qilish | `GET/POST /sales`, `POST /sales/{id}/cancel` |
| To'lov | Nasiya to'lovi, xizmat to'lovi, qaytarish, chek | `/payments`, `/payments/{id}/refund`, `/payments/{id}/receipt` |
| Bildirishnoma | Ko'rik kechikdi, kuchsiz oila, onasiz, xavfli kasallik, davolash tugadi, nasiya qarzi, kam qoldiq, saytdan buyurtma | `/notifications`, `/notifications/reminders` |
| Hisobot | Moliya (tushum, xarajat, foyda, usul, kassir), ishlab chiqarish (hosil, sotilgan kg, ko'rik, paseka unumdorligi), CSV | `/reports/financial`, `/reports/production`, `/reports/payments.csv`, `/dashboard` |
| Boshqaruv | Xodimlar, xarajatlar, ombor (jihoz, oziqa), pasekalar, foydalanuvchi va rollar, audit, sozlamalar | `/employees`, `/expenses`, `/inventory`, `/branches`, `/users`, `/roles`, `/audit-logs`, `/settings` |
| Sayt | Ferma ma'lumoti va mahsulotlar, buyurtma formasi | `GET /public/info`, `POST /public/order-requests` |
| PIN kod | Ilovani ochishda 4 xonali PIN: birinchi kirishda o'rnatiladi, har yangi oynada so'raladi, 5 xatoda sessiya yopiladi, oson PIN'lar rad etiladi | `PUT /auth/pin`, `POST /auth/pin/verify`, `GET /auth/me` (`has_pin`) |
