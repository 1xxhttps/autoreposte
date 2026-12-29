#!/usr/bin/env bash
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "اجرا با sudo"; exit 1; fi
echo "این کار سرویس و کد را حذف می‌کند؛ داده‌ها به‌طور پیش‌فرض حفظ می‌شوند."
read -r -p "حذف سرویس و کدها؟ (yes/no): " ans
[[ "$ans" == "yes" ]] || exit 0
systemctl disable --now titan-reposter || true
rm -f /etc/systemd/system/titan-reposter.service /usr/local/bin/titanctl
systemctl daemon-reload
read -r -p "داده‌ها و secrets هم حذف شوند؟ (type DELETE): " del
if [[ "$del" == "DELETE" ]]; then rm -rf /opt/titan-auto-reposter; else echo "داده‌ها در /opt/titan-auto-reposter باقی ماندند."; fi
