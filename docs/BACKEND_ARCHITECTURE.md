# Backend arxitekturasi

Qatlamlar: `router` (HTTP, permission) -> `service` (biznes qoida, tranzaksiya) -> `repository` (query) -> `models`.

- `core/` - config, database, security, permissions, exceptions, logging, middleware
- `api/` - umumiy dependency'lar va v1 router yig'indisi
- `shared/` - pagination, vaqt, pul, telefon, QR, rasm
- `modules/<nom>/` - faqat kerakli fayllar; kichik modulda bo'sh fayl yaratilmaydi

Qoidalar:
1. Router query yozmaydi; tranzaksiyani so'rov darajasidagi dependency boshqaradi: muvaffaqiyatda commit, xatoda rollback.
2. Xatolar `AppError` avlodlari orqali; javob `{"error": {"code","message","details","request_id"}}`.
3. Pul faqat `Decimal` / `NUMERIC(14,2)`.
4. O'zgartiruvchi amallar `audit_logs` ga o'sha tranzaksiyada yoziladi.
5. Moliyaviy amallarda qator `SELECT ... FOR UPDATE` bilan qulflanadi.
6. Fon ishlar: `python -m app.worker` (advisory lock: bir vaqtda bitta nusxa ishlaydi).
