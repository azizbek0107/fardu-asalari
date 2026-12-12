# Frontend arxitekturasi

- `app/` - router, providerlar, UI store (Zustand)
- `components/ui` - shadcn/ui uslubidagi primitivlar; `layout`, `common`, `tables`
- `features/<nom>` - sahifa, komponent, query hook, zod sxema
- `lib/` - axios instance, query client, formatlash
- Til: JavaScript (JSX). API javoblarining tuzilishi backendning `/api/docs` sahifasida; forma ma'lumotlari zod bilan tekshiriladi

State: server ma'lumoti faqat TanStack Query'da. Zustand'da tema, sidebar va access token (xotirada, localStorage'da emas). Refresh token - httpOnly cookie. Refresh `navigator.locks` bilan tablar orasida ketma-ketlashtiriladi.

Permission UI'da faqat qulaylik uchun; himoya backendda.
