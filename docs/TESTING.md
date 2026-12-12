# Testlar

| Qatlam | Vosita | Nima tekshiriladi |
|---|---|---|
| Unit | pytest | telefon, parol, davr hisoblari, sozlamalar |
| API + DB | pytest, haqiqiy PostgreSQL | uya/ko'rik/davolash qoidalari, hosil taqiqi, ombor, nasiya, ruxsatlar, parallel sotuv va to'lov, migration |
| Frontend | Vitest, Testing Library | pul arifmetikasi, formalar, token yangilash, hook'lar |
| E2E | Playwright, haqiqiy baza + API + production build | 6 qadamli ish kuni (oila → ko'rik → davolash → hosil taqiqi → nasiya sotuv → qarz to'lovi), 16 sahifa x 3 ekran, axe WCAG A/AA, production CSP |

Testlar baza nomi `_test` / `_e2e` / `_perf` bilan tugamasa ishlashdan bosh tortadi.

```bash
cd backend && pytest                                   # TEST_DATABASE_URL bilan boshqa baza
cd frontend && npm test
cd frontend && npm run build && npm run e2e            # E2E_PYTHON, E2E_DATABASE_URL
PW_CHANNEL=msedge npm run e2e                          # Chromium yuklamasdan, o'rnatilgan Edge bilan
```

Frontend JavaScript'da: tur tekshiruvi yo'q, shuning uchun API o'zgarganda E2E testlarni albatta ishga tushiring.
