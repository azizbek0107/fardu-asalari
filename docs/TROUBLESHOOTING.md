# Muammolar

| Belgisi | Sabab va yechim |
|---|---|
| API ishga tushmaydi: `jwt_secret` / `database_url` | `.env` to'ldirilmagan |
| Login bo'ladi, sahifa yangilansa chiqarib yuboradi | HTTP'da `COOKIE_SECURE=true`. HTTPS ishlating; faqat lokal uchun `false` |
| 429 "Urinishlar soni oshib ketdi" | 15 daqiqa kuting; hamma uchun chiqsa, proksi IP sozlamasini tekshiring |
| `No row was found` (settings) | `python -m app.cli seed` bajarilmagan |
| "Pasekani tanlang" | Bir nechta paseka bor: yuqori paneldan pasekani tanlang |
| "Davolash muddati tugamagan" | Bu uyaga (yoki pasekadagi biror uyaga) dori berilgan, kutish muddati tugamagan. Ko'rik va davolash → Davolash yorlig'ida muddatni ko'ring; xato yozuv bo'lsa bekor qiling |
| "Omborda yetarli emas" | Sotuv yoki hosilni bekor qilishda qoldiq yetmaydi: avval hosilni qayd eting yoki inventarizatsiya qiling |
| Bildirishnoma kelmayapti | `worker` ishlayaptimi: `docker compose logs worker` |
| Port band | Lokal portlar: API 8020, Vite 5190, PostgreSQL 5440 |
| Xatoni qidirish | Javobdagi `request_id` ni log'dan toping |
| Administrator parolini unutgan | Boshqa administrator tiklash havolasi beradi; bo'lmasa `create-admin` bilan yangi hisob oching |
| Vitest: "failed to find the runner" (Windows) | Terminal yo'li kichik `c:\` bilan boshlangan. `cd C:\...\frontend` (katta harf) qilib qayta ishga tushiring |
