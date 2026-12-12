# Xavfsizlik

Ichki ko'rib chiqish natijasi (2026-12-02). Tashqi pentest o'tkazilmagan.

| Xavf | Himoya | Test |
|---|---|---|
| SQL injection | faqat bog'langan parametrlar; LIKE belgilar escape | `test_search_filter_sort_and_pagination` |
| XSS | React escape; `innerHTML` yo'q; qat'iy CSP | CSP E2E'da yoqilgan |
| CSRF | Bearer token; refresh cookie SameSite=Strict + `X-Requested-With` | `test_refresh_requires_csrf_header` |
| CORS | standart holatda o'chiq; `*` konfiguratsiyada rad etiladi | `test_settings_reject_unsafe_configuration` |
| Auth chetlab o'tish | har bir endpoint avtomatik tekshiriladi; `none`/soxta JWT | `test_every_endpoint_requires_authentication` |
| Ruxsat chetlab o'tish | backend RBAC; o'zida yo'q huquqni berib bo'lmaydi; paseka doirasi | `test_permissions.py` |
| Brute force | login+IP 5, IP 30, hisob 50 urinish/15 daqiqa; Nginx limit | `test_brute_force_*`, `test_password_spray_*` |
| Parol | Argon2id, kamida 10 belgi, birinchi kirishda almashtirish | `test_auth.py` |
| Token o'g'irlash | access 15 daqiqa, xotirada; refresh httpOnly, aylanadi, takror ishlatilsa sessiya yopiladi | `test_refresh_rotates_*` |
| Fayl yuklash | hajm/piksel limiti, formatlar ro'yxati, qayta kodlash, tasodifiy nom | `test_photo_*`, `test_bad_photo_*` |
| Ma'lumot sizishi | xato tafsiloti yashirin; validatsiya qiymatni qaytarmaydi; log'da query string yo'q | `test_unexpected_error_hides_details` |
| CSV formula | `=+-@` neytrallanadi | `test_csv_export` |
| Takroriy to'lov | `Idempotency-Key` majburiy | `test_parallel_identical_requests_pay_once` |

## Operator uchun
- `JWT_SECRET` ni almashtirish hamma access tokenni bekor qiladi.
- Nginx oldida yana proksi bo'lsa, `set_real_ip_from` ni sozlang, aks holda login limiti hamma uchun umumiy bo'ladi.
- Baza egasi trigger'ni o'chira oladi: DB paroli faqat serverda saqlansin.

## Qolgan xavflar
- Ikki bosqichli autentifikatsiya yo'q.
- Audit jurnali xuddi shu bazada; tashqi nusxasi faqat backup orqali.

## Ilova PIN kodi
4 xonali PIN parol o'rnini bosmaydi: u allaqachon parol bilan ochilgan sessiyani shu qurilmada tez qulfdan chiqaradi. PIN serverda argon2 xeshi sifatida (`users.pin_hash`) saqlanadi; ketma-ket 5 ta xato urinishda (`login_attempts`, kalit `pin:<user>`) sessiya bekor qilinadi va login-parol talab qilinadi. Qulf holati oynaga bog'liq (`sessionStorage`): ilova yopilsa yoki yangi oyna ochilsa, PIN qayta so'raladi. PIN'ni almashtirish uchun joriy parol kerak. Testlar: `backend/tests/test_pin.py`, `frontend/e2e/pin.spec.js`.
