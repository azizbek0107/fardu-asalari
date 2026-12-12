#!/usr/bin/env bash
# Sets up (or updates) AsalAri Pro on an Oracle Cloud "Always Free" Ubuntu server.
# Run on the server from the project folder:   sudo bash deploy/oracle/setup-server.sh
# Safe to run again after uploading a new version: secrets, data and the admin account are kept.
#
#   DOMAIN=example.uz     use your own domain (its A record must point to this server)
#   ACME_EMAIL=me@x.uz    address Let's Encrypt writes to about the certificate (optional)
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$APP_DIR"
COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.oracle.yml)
log() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }

[[ $EUID -eq 0 ]] || { echo "sudo bilan ishga tushiring: sudo bash $0"; exit 1; }

log "1/7 Tizim yangilanmoqda"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q ca-certificates curl unattended-upgrades iptables-persistent >/dev/null
# Security updates install themselves.
dpkg-reconfigure -f noninteractive unattended-upgrades >/dev/null 2>&1 || true

log "2/7 Docker"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sh
fi
systemctl enable --now docker >/dev/null

log "3/7 Swap (frontend build uchun zaxira xotira)"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

log "4/7 Firewall: 80 va 443 portlar"
# Oracle's Ubuntu images reject everything except SSH in iptables, even when the cloud
# Security List allows it. Open web ports before that REJECT rule and keep it after reboot.
open_port() {  # $1 = tcp|udp, $2 = port
  iptables -C INPUT -p "$1" --dport "$2" -j ACCEPT 2>/dev/null && return
  local reject
  reject="$(iptables -L INPUT --line-numbers -n | awk '$2 == "REJECT" {print $1; exit}')"
  if [[ -n "$reject" ]]; then iptables -I INPUT "$reject" -p "$1" --dport "$2" -j ACCEPT
  else iptables -A INPUT -p "$1" --dport "$2" -j ACCEPT; fi
}
open_port tcp 80
open_port tcp 443
open_port udp 443
netfilter-persistent save >/dev/null

log "5/7 Sozlamalar (.env)"
PUBLIC_IP="$(curl -fsS4 https://ifconfig.me || curl -fsS4 https://api.ipify.org)"
if [[ ! -f .env ]]; then
  rand() { tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$1"; }
  cat > .env <<ENV
# Created by deploy/oracle/setup-server.sh. Keep this file secret; it is never uploaded back.
ENVIRONMENT=production
POSTGRES_DB=asalari
POSTGRES_USER=asalari
POSTGRES_PASSWORD=$(rand 32)
JWT_SECRET=$(rand 64)
COOKIE_SECURE=true
DOCS_ENABLED=false
FARM_TIMEZONE=Asia/Tashkent
DOMAIN=${DOMAIN:-${PUBLIC_IP//./-}.sslip.io}
ACME_EMAIL=${ACME_EMAIL:-}
ENV
  chmod 600 .env
elif [[ -n "${DOMAIN:-}" ]]; then
  sed -i "s/^DOMAIN=.*/DOMAIN=$DOMAIN/" .env
fi
SITE_DOMAIN="$(grep '^DOMAIN=' .env | cut -d= -f2)"

log "6/7 Ilova yig'ilmoqda va ishga tushirilmoqda (birinchi marta 5-10 daqiqa)"
"${COMPOSE[@]}" up -d --build --remove-orphans
for _ in $(seq 1 60); do
  [[ "$(docker inspect -f '{{.State.Health.Status}}' "$("${COMPOSE[@]}" ps -q api)" 2>/dev/null)" == healthy ]] && break
  sleep 5
done
docker image prune -f >/dev/null

ADMIN_NOTE="mavjud administrator saqlandi"
if ! "${COMPOSE[@]}" exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select 1 from users limit 1"' | grep -q 1; then
  ADMIN_PASSWORD="Asal-$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 12)"
  "${COMPOSE[@]}" exec -T -e ADMIN_PASSWORD="$ADMIN_PASSWORD" api python -m app.cli create-admin admin --full-name "Bosh administrator"
  ADMIN_NOTE="login: admin   parol: $ADMIN_PASSWORD   (kirgandan keyin almashtiring)"
fi

log "7/7 Har kuni 03:00 da backup (14 kun saqlanadi)"
mkdir -p /var/backups/asalari
cat > /etc/cron.d/asalari-backup <<CRON
0 3 * * * root cd $APP_DIR && KEEP_DAYS=14 bash scripts/backup.sh /var/backups/asalari >> /var/log/asalari-backup.log 2>&1
CRON

printf '\n\033[1;32mTayyor!\033[0m\n'
echo "Manzil:   https://$SITE_DOMAIN"
echo "Kirish:   $ADMIN_NOTE"
echo "Backup:   /var/backups/asalari (har kuni 03:00)"
echo "Holat:    cd $APP_DIR && sudo docker compose -f docker-compose.yml -f docker-compose.oracle.yml ps"
