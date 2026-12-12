# Backup va restore

```bash
scripts/backup.sh backups           # Docker
0 3 * * * cd /opt/asalari && scripts/backup.sh /backup >> /var/log/asalari-backup.log 2>&1   # cron
```

Natija: `asalari_<vaqt>.dump`, `.sha256` va `_uploads.tgz` (rasmlar). Fayl `pg_restore --list` bilan tekshiriladi. 30 kundan eski nusxalar o'chiriladi (`KEEP_DAYS`). Nusxani boshqa serverga ham ko'chiring.

## Tiklash
`scripts/restore.sh backups/asalari_X.dump` checksum'ni tekshiradi va **faqat bo'sh bazaga** bitta tranzaksiyada yozadi.

Ishlayotgan bazani almashtirish:
1. `docker compose stop web api worker`
2. Joriy holatdan ham backup oling.
3. `docker compose exec db sh -c 'psql -U $POSTGRES_USER -d postgres -c "ALTER DATABASE asalari RENAME TO asalari_old" -c "CREATE DATABASE asalari"'`
4. `scripts/restore.sh ...`
5. `docker compose up -d`; tekshirgach `asalari_old` ni o'chiring.
6. Rasmlar: `docker compose exec -T api tar -C /data -xzf - < backups/asalari_X_uploads.tgz`

Oyda bir marta tiklashni sinov bazasida mashq qiling. Skriptlar SportZal Pro loyihasidan o'zgarishsiz olingan va u yerda sinalgan; AsalAri bazasida tiklash hali alohida mashq qilinmagan.
