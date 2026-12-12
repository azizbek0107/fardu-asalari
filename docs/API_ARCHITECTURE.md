# API arxitekturasi

- Prefiks `/api/v1`. OpenAPI: `/api/docs` (`DOCS_ENABLED=false` bilan o'chiriladi).
- Auth: `Authorization: Bearer <access>`; refresh - `POST /auth/refresh` (httpOnly cookie va `X-Requested-With` header).
- Ro'yxatlar: `?page=1&page_size=20` -> `{items,total,page,page_size}`; `page_size` <= 100.
- Pul JSON'da string (`"350000.00"`): float yo'qotishi bo'lmasligi uchun.
- Sana ISO-8601, vaqt UTC.
- Pul yaratuvchi POST'lar `Idempotency-Key` header'ini **talab qiladi**; takror so'rov dastlabki natijani qaytaradi, boshqa tana bilan kelsa 409.
- Xatolar: 401 autentifikatsiya, 403 ruxsat, 404, 409 holat to'qnashuvi, 422 validatsiya, 429 limit.
