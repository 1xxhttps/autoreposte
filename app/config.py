from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"تنظیم ضروری {name} در فایل .env وارد نشده است.")
    return value

@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_id: int
    api_id: int
    api_hash: str
    gemini_api_key: str
    destination: str
    timezone: str
    phone: str
    db_path: Path
    session_path: Path

def load_config() -> Config:
    try:
        admin_id = int(_required("ADMIN_ID"))
        api_id = int(_required("TELEGRAM_API_ID"))
    except ValueError as exc:
        raise RuntimeError("ADMIN_ID و TELEGRAM_API_ID باید عدد باشند.") from exc
    tz = os.getenv("TIMEZONE", "UTC").strip() or "UTC"
    try:
        ZoneInfo(tz)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(f"منطقه زمانی نامعتبر است: {tz}") from exc
    data_dir = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).expanduser()
    data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    return Config(
        bot_token=_required("TELEGRAM_BOT_TOKEN"), admin_id=admin_id,
        api_id=api_id, api_hash=_required("TELEGRAM_API_HASH"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        destination=os.getenv("DESTINATION", "@xh1xbet").strip(),
        timezone=tz, phone=os.getenv("TELEGRAM_PHONE", "").strip(),
        db_path=data_dir / "titan.sqlite3", session_path=data_dir / "telethon.session",
    )
