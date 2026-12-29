from __future__ import annotations
import asyncio
import logging
from telegram import Bot
from telegram.error import RetryAfter, TimedOut, NetworkError
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from .formatter import format_post, classify_result
logger = logging.getLogger(__name__)

class Relay:
    def __init__(self, client: TelegramClient, bot: Bot, db, config):
        self.client, self.bot, self.db, self.config = client, bot, db, config
        self._album_buffers = {}
        self._album_tasks = {}
        self._lock = asyncio.Lock()

    async def start(self):
        self.client.add_event_handler(self.on_new_message, events.NewMessage())
        self.client.add_event_handler(self.on_album, events.Album())
        for row in self.db.sources(enabled_only=True):
            try:
                await self.client.get_entity(row["username"])
            except Exception as exc:
                self.db.log("WARNING", f"Source unavailable {row['username']}: {type(exc).__name__}")
        logger.info("Relay handlers registered")

    def _allowed_source(self, chat):
        username = getattr(chat, "username", None)
        if not username: return None
        name = "@" + username
        return name if any(r["username"].lower() == name.lower() for r in self.db.sources(enabled_only=True)) else None

    async def on_new_message(self, event):
        if event.message.grouped_id:
            return
        chat = await event.get_chat()
        source = self._allowed_source(chat)
        if not source or event.message.out: return
        await self._forward(source, event.message)

    async def on_album(self, event):
        chat = await event.get_chat()
        source = self._allowed_source(chat)
        if not source: return
        key = (source, event.grouped_id)
        async with self._lock:
            self._album_buffers.setdefault(key, []).extend(event.messages)
            task = self._album_tasks.get(key)
            if task: task.cancel()
            self._album_tasks[key] = asyncio.create_task(self._flush_album(key))

    async def _flush_album(self, key):
        await asyncio.sleep(1.2)
        async with self._lock:
            messages = sorted(self._album_buffers.pop(key, []), key=lambda m: m.id)
            self._album_tasks.pop(key, None)
        if not messages: return
        # One caption per media group; copy all media in source order.
        fresh = [m for m in messages if not self.db.is_processed(key[0], m.id)]
        if not fresh: return
        caption = next((m.message for m in fresh if m.message), "")
        text = format_post(caption, key[0], self.db.setting("signature", "@xh1xbet"),
                           self.db.setting("template", "default"),
                           self.db.setting("remove_ads", "1") == "1")
        try:
            media = []
            for i, msg in enumerate(fresh[:10]):
                path = await self.client.download_media(msg, file=bytes)
                if path:
                    from telegram import InputMediaPhoto, InputMediaVideo
                    mime = getattr(getattr(msg, "file", None), "mime_type", "") or ""
                    cls = InputMediaVideo if mime.startswith("video/") else InputMediaPhoto
                    media.append(cls(media=path, caption=text if i == 0 else None))
            if media:
                sent = await self.bot.send_media_group(self.db.setting("destination", self.config.destination), media=media)
                dest_id = sent[0].message_id
            else:
                sent_msg = await self.bot.send_message(self.db.setting("destination", self.config.destination), text)
                dest_id = sent_msg.message_id
            for msg in fresh:
                self.db.mark_processed(key[0], msg.id, "published", str(key[1]), dest_id)
                self.db.publication(key[0], msg.id, dest_id)
        except Exception as exc:
            self.db.log("ERROR", f"Album forward failed source={key[0]} ids={','.join(str(m.id) for m in fresh)} error={type(exc).__name__}")
            for msg in fresh:
                self.db.mark_processed(key[0], msg.id, "error", str(key[1]), error=type(exc).__name__)

    async def _forward(self, source, message):
        if self.db.is_processed(source, message.id): return
        text = format_post(message.message or "", source, self.db.setting("signature", "@xh1xbet"),
                           self.db.setting("template", "default"), self.db.setting("remove_ads", "1") == "1")
        destination = self.db.setting("destination", self.config.destination)
        try:
            if message.media:
                data = await self.client.download_media(message, file=bytes)
                if data:
                    # Media caption limit is 1024 characters.
                    caption = text[:1024]
                    mime = getattr(getattr(message, "file", None), "mime_type", "") or ""
                    if mime.startswith("video/"):
                        sent = await self.bot.send_video(destination, data, caption=caption)
                    elif mime.startswith("audio/"):
                        sent = await self.bot.send_audio(destination, data, caption=caption)
                    elif mime.startswith("image/") or getattr(message, "photo", None):
                        sent = await self.bot.send_photo(destination, data, caption=caption)
                    else:
                        sent = await self.bot.send_document(destination, data, caption=caption)
                else:
                    sent = await self.bot.send_message(destination, text)
            else:
                sent = await self.bot.send_message(destination, text)
            self.db.mark_processed(source, message.id, "published", destination_message_id=sent.message_id)
            self.db.publication(source, message.id, sent.message_id, result=classify_result(message.message or ""))
        except FloodWaitError as exc:
            await asyncio.sleep(min(exc.seconds, 300))
            self.db.log("WARNING", f"Telethon FloodWait {exc.seconds}s for {source}")
        except RetryAfter as exc:
            await asyncio.sleep(float(exc.retry_after))
            self.db.log("WARNING", f"Bot API rate limited source={source}")
        except (TimedOut, NetworkError) as exc:
            self.db.log("WARNING", f"Temporary forwarding failure source={source} type={type(exc).__name__}")
        except Exception as exc:
            self.db.log("ERROR", f"Forward failed source={source} message={message.id} type={type(exc).__name__}")
            self.db.mark_processed(source, message.id, "error", error=type(exc).__name__)
