#!/usr/bin/env bash
set -Eeuo pipefail
if [[ $EUID -ne 0 ]]; then echo "اجرا با sudo: sudo bash install.sh"; exit 1; fi
APP="/opt/titan-auto-reposter"
echo "=== TITAN AUTO REPOSTER installer ==="
read -r -s -p "Telegram Bot Token: " BOT_TOKEN; echo
read -r -p "Telegram Admin ID (عدد): " ADMIN_ID
[[ "$ADMIN_ID" =~ ^[0-9]+$ ]] || { echo "ADMIN_ID باید عدد باشد"; exit 1; }
read -r -p "Telegram API ID (عدد): " API_ID
[[ "$API_ID" =~ ^[0-9]+$ ]] || { echo "API ID باید عدد باشد"; exit 1; }
read -r -s -p "Telegram API Hash: " API_HASH; echo
read -r -s -p "Gemini API Key (اختیاری، Enter برای رد): " GEMINI_KEY; echo
read -r -p "کانال مقصد [@xh1xbet]: " DEST; DEST="${DEST:-@xh1xbet}"
read -r -p "منطقه زمانی [Asia/Tehran]: " TZ; TZ="${TZ:-Asia/Tehran}"
read -r -p "شماره تلفن تلگرام (اختیاری؛ ورود بعداً در ترمینال): " PHONE
command -v apt-get >/dev/null || { echo "این نصب‌کننده برای Ubuntu/Debian است."; exit 1; }
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv python3-pip ca-certificates tzdata
id titan >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/titan --shell /usr/sbin/nologin titan
mkdir -p "$APP"
# Preserve existing data, .env, and Telethon session on reinstall.
if [[ "$(realpath "$(dirname "$0")")" != "$APP" ]]; then
  tar --exclude='./.git' --exclude='./.venv' -C "$(dirname "$0")" -cf - . | tar -C "$APP" -xf -
fi
mkdir -p "$APP/data"
python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install --upgrade pip
"$APP/.venv/bin/pip" install -r "$APP/requirements.txt"
if [[ ! -f "$APP/.env" ]]; then
  cat > "$APP/.env" <<EOF
TELEGRAM_BOT_TOKEN=$BOT_TOKEN
ADMIN_ID=$ADMIN_ID
TELEGRAM_API_ID=$API_ID
TELEGRAM_API_HASH=$API_HASH
GEMINI_API_KEY=$GEMINI_KEY
DESTINATION=$DEST
TIMEZONE=$TZ
TELEGRAM_PHONE=$PHONE
DATA_DIR=$APP/data
EOF
else
  echo "فایل .env موجود است؛ برای جلوگیری از تخریب تنظیمات، حفظ شد."
  echo "اگر قصد تعویض credentials دارید، آن را با ویرایشگر امن تغییر دهید."
fi
chmod 600 "$APP/.env"
chown -R titan:titan "$APP"
chmod 700 "$APP/data"
install -m 755 "$APP/scripts/titanctl" /usr/local/bin/titanctl
install -m 644 "$APP/systemd/titan-reposter.service" /etc/systemd/system/titan-reposter.service
systemctl daemon-reload
systemctl enable titan-reposter
echo
echo "نصب فایل‌ها تمام شد. اکنون ورود Telethon را در ترمینال امن VPS انجام دهید."
echo "برای جلوگیری از قطع‌شدن ورودی تعاملی systemd، ابتدا یک‌بار برنامه را به شکل زیر اجرا کنید:"
sudo -u titan bash -c "cd '$APP' && '$APP/.venv/bin/python' -m app.bot" || {
  echo "اجرای اولیه متوقف شد یا خطا داشت. علت را بررسی کنید؛ سرویس هنوز ممکن است اجرا نشود."
}
systemctl restart titan-reposter || true
systemctl --no-pager --full status titan-reposter || true
journalctl -u titan-reposter -n 40 --no-pager || true
echo "دستورات: titanctl status | logs | test | backup"
