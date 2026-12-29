from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.types import Channel
from .security import normalize_channel

async def validate_source(client: TelegramClient, raw: str):
    username = normalize_channel(raw)
    entity = await client.get_entity(username)
    if not isinstance(entity, Channel) or not getattr(entity, "broadcast", False):
        raise ValueError("این شناسه به یک کانال عمومی قابل‌دسترسی تبدیل نشد.")
    return username, entity.id
