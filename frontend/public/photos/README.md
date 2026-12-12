# Rasmlar

Bo'lim rasmlari ilovaga qo'shib yuborilmaydi: ular asl internet manzillaridan yuklanadi
(`src/lib/photos.js`, `PHOTO_URLS`). Birinchi ochilishda qurilma ularni yuklab oladi, keyin
`public/sw.js` va brauzer keshi ularni qurilmaning o'zidan beradi (internetsiz ham).

Sahifa foni uchun xira nusxa qurilmada bir marta tayyorlanadi va keshda saqlanadi (CORS ruxsat
bergan manzillar uchun; qolganlarida CSS xiralashtirish ishlatiladi).

O'z rasmlaringizni qo'yish: `PHOTO_URLS` dagi manzillarni almashtiring va yangi saytni CSP ga
qo'shing (`infrastructure/nginx/security.inc`, `backend/app/core/spa.py`, `public/sw.js` dagi HOSTS).

Bu papkadagi `.jpg` fayllar faqat eski lokal nusxalar (git'ga kirmaydi).
