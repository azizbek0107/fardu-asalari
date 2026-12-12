# Render'ga joylash (bepul)

Bitta veb-xizmat (sayt + API + fon ishlari) va bepul PostgreSQL. Sozlamalar `render.yaml` da.

## Qadamlar

1. Loyihani GitHub'dagi **private** repozitoriyga yuklang.
2. https://render.com → GitHub orqali kiring → **New → Blueprint** → repozitoriyni tanlang.
3. Render `ADMIN_PASSWORD` ni so'raydi: kamida 10 belgi, "admin" so'zisiz. Bu `admin` loginining paroli.
4. **Apply** → 5–10 daqiqada sayt `https://asalari-xxxx.onrender.com` manzilida ochiladi.

## Bepul tarif cheklovlari

- 15 daqiqa hech kim kirmasa xizmat uxlaydi; keyingi ochilish ~1 daqiqa kutadi.
- Bepul PostgreSQL **30 kundan keyin o'chiriladi** (Render qoidasi). Undan oldin pullik bazaga
  ($6/oy) o'ting yoki ma'lumotni Neon kabi bepul bazaga ko'chiring va `DATABASE_URL` ni almashtiring.
- Disk vaqtinchalik: yuklangan rasmlar qayta joylashda o'chadi.
- Internetdan olingan namuna rasmlar (`frontend/public/photos`) repozitoriyga kirmaydi, saytda fon rasmlarsiz chiqadi.

## Yangilash

GitHub'ga yangi commit yuborilsa, Render o'zi qayta yig'adi (`autoDeploy: true`).
Migratsiyalar har ishga tushishda avtomatik bajariladi (`deploy/render/start.sh`).
