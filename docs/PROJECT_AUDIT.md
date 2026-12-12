# Loyiha auditi: SportZal Pro'dan nima olindi

AsalAri Pro SportZal Pro kod bazasidan boshlangan. Quyida nima o'zgarishsiz, nima moslashtirilgan va nima yangidan yozilgani.

## O'zgarishsiz (faqat nom va matn)
- `core/`: konfiguratsiya, DB sessiya, xatolar, logging, middleware, JWT/argon2 xavfsizlik
- `shared/`: pagination, idempotency, QR generator, telefon/pul turlari, vaqt (`clock`)
- Modullar: `auth` (login, refresh, parolni tiklash), `users` (rollar), `audit`, `branches` (paseka), `employees`, `expenses` (kategoriyalar asalarichilikka), `inventory`
- Frontend: UI komponentlari, jadval, forma, auth oqimi, layout, sozlamalar (foydalanuvchilar, rollar, audit, to'lov usullari)
- Infra: Docker, Nginx, CI, backup/restore

## Moslashtirilgan
- `payments`: abonement o'rniga sotuvga bog'langan; mijoz ixtiyoriy (chakana savdo)
- `notifications`: abonement ogohlantirishlari o'rniga ko'rik, kasallik, onasiz oila, davolash, nasiya
- `reports`: "faoliyat" hisoboti o'rniga ishlab chiqarish (hosil, sotilgan kg, paseka unumdorligi)
- `settings`: muzlatish/kirish qoidalari o'rniga ko'rik oralig'i, kuchsiz oila chegarasi, davolash muddati, nasiya
- `public`: tarif/trener/jadval o'rniga mahsulot katalogi; "bepul sinov" o'rniga buyurtma formasi
- Login sahifasi yangidan: paseka rasmi, sichqoncha ortidan yorishadigan asal katagi, uchib yuruvchi arilar, tepasidan asal oqib tushgan karta
- Rang sxemasi: binafsha o'rniga asal-amber

## Yangidan yozilgan
`hives`, `inspections` (+ davolash), `harvests`, `products` (+ ombor jurnali), `customers`, `sales` — backend modullari, testlari va frontend sahifalari.

## Olib tashlangan
`members`, `memberships`, `subscriptions`, `attendance`, `trainers`, `schedules`, `legacy_import`, eski `legacy/`, `flutter_app/`, `mobile/`, `prototypes/`.

## Ma'lum cheklovlar
- Mahsulot qoldig'i butun ferma uchun bitta (pasekalar bo'yicha alohida ombor yo'q).
- Uya boshqa pasekaga ko'chirilganda eski joylashuv tarixi saqlanmaydi (faqat audit jurnalida).
- `frontend/public/photos/` dagi rasmlar internetdan olingan namunalar; ommaga chiqarishdan oldin almashtirilishi kerak.
