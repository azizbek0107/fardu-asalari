# AsalAri Pro'ni Oracle Cloud'ga (tekin) joylash

Natija: `https://<server-ip>.sslip.io` (yoki o'z domeningiz) manzilida ishlaydigan AsalAri — HTTPS,
PostgreSQL baza, fon xizmati va har kungi backup bilan. Oracle "Always Free" tarifi muddatsiz tekin.

Kerak bo'ladi: bank kartasi (faqat tasdiqlash uchun, pul yechilmaydi), telefon raqam, email.

---

## 1. Oracle Cloud'da ro'yxatdan o'tish (10 daqiqa)

1. <https://signup.oraclecloud.com> sahifasini oching.
2. Mamlakat, ism, email kiriting → emailga kelgan havolani bosing.
3. Parol o'rnating. **Cloud Account Name** — istalgan nom (masalan `asalari`).
4. **Home Region** — eng muhim tanlov, keyin o'zgartirib bo'lmaydi. Tekin serverlar faqat shu
   mintaqada beriladi. Tavsiya: **Germany Central (Frankfurt)** yoki **UK South (London)**.
5. Manzil va telefon raqamni kiriting, keyin bank kartasini qo'shing (Visa/Mastercard;
   Humo/Uzcard ishlamasligi mumkin). Kartadan vaqtincha ~$1 band qilinib, qaytariladi.
6. Hisob tayyor bo'lishini kuting (bir necha daqiqa, ba'zan bir soatgacha).

> Hisob "Always Free" holatida qoladi: pulli tarifga o'zingiz o'tmaguningizcha hech narsa yechilmaydi.

## 2. Tekin server yaratish (5 daqiqa)

1. Oracle konsolida: **☰ → Compute → Instances → Create instance**.
2. **Name**: `asalari`.
3. **Image and shape → Edit**:
   - **Image**: *Change image* → **Canonical Ubuntu 24.04**.
   - **Shape**: *Change shape* → **Ampere** → **VM.Standard.A1.Flex** → **2 OCPU, 12 GB** xotira.
     Yonida "Always Free-eligible" yozuvi bo'lishi kerak.
4. **Networking**: standart qoldiring; **Assign a public IPv4 address** yoqilgan bo'lsin.
5. **Add SSH keys** → **Generate a key pair for me** → **Save private key** tugmasini bosing.
   Yuklangan faylni (masalan `ssh-key-2026-12-12.key`) xavfsiz joyga saqlang — usiz serverga kira olmaysiz.
6. **Create**. 1–2 daqiqada holat **Running** bo'ladi. **Public IP address** ni yozib oling
   (masalan `130.61.25.7`).

> **"Out of capacity"** xatosi chiqsa: shu mintaqada ARM joy vaqtincha tugagan. Bir necha soatdan keyin
> qayta urinib ko'ring yoki **Availability domain** ni boshqasiga almashtiring.

## 3. 80 va 443 portlarni ochish (2 daqiqa)

1. Instance sahifasida: **Primary VNIC → Subnet** havolasini bosing → **Security Lists** →
   **Default Security List...** → **Add Ingress Rules**.
2. Bitta qoida qo'shing:
   - **Source CIDR**: `0.0.0.0/0`
   - **IP Protocol**: TCP
   - **Destination Port Range**: `80,443`
3. **Add Ingress Rules**.

(Serverning ichki firewall'ini sozlash skripti o'zi ochadi.)

## 4. Loyihani yuklash va o'rnatish (bitta buyruq, 10–15 daqiqa)

Kompyuteringizda, loyiha papkasida PowerShell oching va IP hamda kalit faylini qo'yib ishga tushiring:

```powershell
powershell -ExecutionPolicy Bypass -File deploy\oracle\upload.ps1 -Ip 130.61.25.7 -Key "C:\Users\USER\Downloads\ssh-key-2026-12-12.key"
```

Birinchi ulanishda "Are you sure you want to continue connecting" savoliga `yes` deb javob bering.

Skript nima qiladi:
1. Loyihani arxivlab serverga yuboradi (`.env`, `node_modules` va boshqa keraksiz fayllarsiz).
2. Serverda: tizimni yangilaydi, Docker o'rnatadi, firewall'da 80/443 ni ochadi.
3. Maxfiy kalitlarni (baza paroli, JWT kaliti) tasodifiy yaratadi — ular faqat serverda qoladi.
4. Ilovani yig'ib ishga tushiradi, HTTPS sertifikatini avtomatik oladi.
5. Administrator yaratadi va **login-parolni ekranga chiqaradi** — yozib oling.
6. Har kuni 03:00 da backup sozlaydi (`/var/backups/asalari`, 14 kun saqlanadi).

Oxirida shunga o'xshash yozuv chiqadi:

```
Tayyor!
Manzil:   https://130-61-25-7.sslip.io
Kirish:   login: admin   parol: Asal-xxxxxxxxxxxx   (kirgandan keyin almashtiring)
```

Brauzerda manzilni oching, kiring va PIN kod o'rnating.

## Yangilash

Kompyuterda o'zgartirish kiritgandan keyin xuddi shu buyruqni qayta ishga tushiring — ma'lumotlar,
foydalanuvchilar va sozlamalar saqlanib qoladi, baza migratsiyalari o'zi qo'llanadi.

## O'z domeningizni ulash (ixtiyoriy)

1. Domen sozlamalarida `A` yozuvini server IP manziliga yo'naltiring (masalan `asal.uz → 130.61.25.7`).
2. Bir necha daqiqadan keyin:

```powershell
powershell -ExecutionPolicy Bypass -File deploy\oracle\upload.ps1 -Ip 130.61.25.7 -Key "...key" -Domain asal.uz -Email siz@mail.uz
```

## Foydali buyruqlar (serverda)

Serverga kirish: `ssh -i "C:\...\ssh-key.key" ubuntu@130.61.25.7`

| Nima | Buyruq |
|---|---|
| Holat | `cd /opt/asalari && sudo docker compose -f docker-compose.yml -f docker-compose.oracle.yml ps` |
| Jurnal | `... logs -f api` (yoki `worker`, `caddy`) |
| Qayta ishga tushirish | `... restart` |
| Qo'lda backup | `cd /opt/asalari && sudo bash scripts/backup.sh /var/backups/asalari` |
| Backup'lar | `ls -lh /var/backups/asalari` |

Backup'larni vaqti-vaqti bilan kompyuteringizga ham ko'chiring:
`scp -i "...key" "ubuntu@130.61.25.7:/var/backups/asalari/*" D:\AsalAri-backup\`

## Muammolar

| Belgisi | Yechim |
|---|---|
| `scp`/`ssh` ulanmaydi | IP to'g'rimi, server **Running**mi, kalit fayli yo'li to'g'rimi |
| Sayt ochilmaydi | 3-bosqichdagi Security List qoidasi qo'shilganmi |
| Sertifikat xatosi | Birinchi ochilishda 1–2 daqiqa kuting; `logs caddy` ni ko'ring |
| Kirgandan keyin chiqarib yuboradi | Manzil `https://` bilan ochilganini tekshiring |
