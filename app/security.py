import re
from urllib.parse import urlparse

USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")

def normalize_channel(value: str) -> str:
    value = (value or "").strip()
    if value.startswith("@"):
        value = value[1:]
    elif value.startswith(("https://t.me/", "http://t.me/")):
        parsed = urlparse(value)
        if parsed.netloc.lower() not in {"t.me", "www.t.me"}:
            raise ValueError("فقط لینک عمومی t.me پشتیبانی می‌شود.")
        value = parsed.path.strip("/").split("/")[0]
    elif "://" in value or "/" in value:
        raise ValueError("لینک کانال نامعتبر است.")
    if not USERNAME_RE.fullmatch(value):
        raise ValueError("نام کاربری کانال عمومی معتبر نیست.")
    return "@" + value

def mask_secret(value: str) -> str:
    if not value:
        return "(خالی)"
    if len(value) < 8:
        return "***"
    return value[:3] + "…" + value[-3:]
