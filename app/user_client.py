from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
import logging
logger = logging.getLogger(__name__)

async def connect_user(config):
    client = TelegramClient(str(config.session_path.with_suffix("")), config.api_id, config.api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        phone = config.phone
        if not phone:
            phone = input("شماره تلفن حساب تلگرام را در ترمینال امن VPS وارد کنید: ").strip()
        await client.send_code_request(phone)
        code = input("کد ورود تلگرام (فقط در ترمینال VPS): ").strip()
        try:
            await client.sign_in(phone=phone, code=code)
        except SessionPasswordNeededError:
            password = input("رمز تأیید دومرحله‌ای (فقط در ترمینال VPS): ")
            await client.sign_in(password=password)
    try: config.session_path.parent.chmod(0o700)
    except OSError: pass
    return client
