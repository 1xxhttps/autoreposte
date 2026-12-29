from __future__ import annotations
import asyncio, logging, signal
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from .config import load_config
from .database import Database
from .user_client import connect_user
from .relay import Relay
from .admin import start, menu, text_action

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

async def run():
    config = load_config()
    db = Database(config.db_path, config.timezone)
    db.set_setting("destination", db.setting("destination", config.destination))
    db.set_setting("signature", db.setting("signature", "@xh1xbet"))
    db.set_setting("template", db.setting("template", "default"))
    db.set_setting("remove_ads", db.setting("remove_ads", "1"))
    client = await connect_user(config)
    app = Application.builder().token(config.bot_token).build()
    app.bot_data.update(config=config, db=db, client=client)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_action, block=False), group=0)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu), group=1)
    relay = Relay(client, app.bot, db, config)
    await relay.start()
    async with app:
        await app.start()
        if app.updater:
            await app.updater.start_polling(drop_pending_updates=False)
        logger.info("TITAN AUTO REPOSTER started")
        try:
            await client.run_until_disconnected()
        finally:
            if app.updater: await app.updater.stop()
            await app.stop()
            await client.disconnect()

def main():
    asyncio.run(run())
if __name__ == "__main__": main()
