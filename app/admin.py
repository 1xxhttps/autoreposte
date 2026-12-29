from __future__ import annotations
import os, json, tempfile
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ContextTypes
from .security import normalize_channel
from .source_manager import validate_source
from .reports import render_daily_report

MAIN = [["📡 وضعیت ربات", "🆕 آخرین پست‌ها"], ["📚 کانال‌های منبع", "📊 گزارش امروز"], ["❓ راهنما", "🛠 پنل مدیریت"]]
ADMIN = [
 ["➕ افزودن کانال", "➖ حذف کانال"],
 ["📋 فهرست منابع", "🔀 روشن/خاموش منبع"],
 ["🎯 تنظیم مقصد", "🔑 تغییر Gemini Key"],
 ["🧩 قالب انتشار", "✍️ امضای کانال"],
 ["🧹 حذف تبلیغات", "🩺 سلامت و خطاها"],
 ["📈 آمار انتشار", "💾 پشتیبان‌گیری"],
 ["⬅️ منوی اصلی"]
]
def is_admin(update, config):
    return bool(update.effective_user and update.effective_user.id == config.admin_id)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user: return
    kb = ReplyKeyboardMarkup(MAIN, resize_keyboard=True)
    await update.effective_message.reply_text("به TITAN AUTO REPOSTER خوش آمدید.", reply_markup=kb)

async def menu(update, context):
    text = update.effective_message.text or ""
    config, db, client = context.application.bot_data["config"], context.application.bot_data["db"], context.application.bot_data["client"]
    if text == "⬅️ منوی اصلی":
        await update.effective_message.reply_text("منوی اصلی", reply_markup=ReplyKeyboardMarkup(MAIN, resize_keyboard=True)); return
    if text == "🛠 پنل مدیریت":
        if not is_admin(update, config): return await update.effective_message.reply_text("دسترسی غیرمجاز.")
        await update.effective_message.reply_text("پنل مدیریت", reply_markup=ReplyKeyboardMarkup(ADMIN, resize_keyboard=True)); return
    if text == "❓ راهنما":
        return await update.effective_message.reply_text("ادمین از پنل، منابع عمومی قابل‌دسترسی را اضافه کند. ربات فقط پست‌های جدید را می‌خواند؛ برای انتشار مقصد، بات باید در کانال مقصد دسترسی ارسال داشته باشد.")
    if text == "📡 وضعیت ربات":
        return await update.effective_message.reply_text(f"سرویس فعال است.\nمنابع فعال: {len(db.sources(True))}\nمقصد: {db.setting('destination', config.destination)}")
    if text == "📚 کانال‌های منبع" or text == "📋 فهرست منابع":
        rows = db.sources()
        return await update.effective_message.reply_text("\n".join(f"{r['username']} — {'روشن' if r['enabled'] else 'خاموش'}" for r in rows) or "هنوز منبعی اضافه نشده.")
    if text == "📊 گزارش امروز" or text == "📈 آمار انتشار":
        return await update.effective_message.reply_text(render_daily_report(db))
    if text == "🆕 آخرین پست‌ها":
        rows = db.recent_publications()
        return await update.effective_message.reply_text("\n".join(f"#{r['id']} {r['source']} پیام {r['source_message_id']} — {r['result']}" for r in rows) or "هنوز پستی منتشر نشده.")
    if not is_admin(update, config): return
    if text == "➕ افزودن کانال":
        context.user_data["action"] = "add_source"
        return await update.effective_message.reply_text("لینک یا username کانال عمومی را بفرستید (مثال: @channelname).")
    if text == "➖ حذف کانال":
        context.user_data["action"] = "remove_source"
        return await update.effective_message.reply_text("username منبعی که باید حذف شود را بفرستید.")
    if text == "🔀 روشن/خاموش منبع":
        context.user_data["action"] = "toggle_source"
        return await update.effective_message.reply_text("username منبع را بفرستید.")
    if text == "🎯 تنظیم مقصد":
        context.user_data["action"] = "destination"
        return await update.effective_message.reply_text("مقصد جدید را بفرستید (مثال: @xh1xbet). بات باید در مقصد مجاز به ارسال باشد.")
    if text == "🔑 تغییر Gemini Key":
        context.user_data["action"] = "gemini"
        return await update.effective_message.reply_text("کلید Gemini جدید را بفرستید. در چت ذخیره یا نمایش داده نمی‌شود؛ برای امنیت بیشتر این کار را در گفتگوی خصوصی انجام دهید.")
    if text == "🧩 قالب انتشار":
        context.user_data["action"] = "template"
        return await update.effective_message.reply_text("قالب را بفرستید: default یا original")
    if text == "✍️ امضای کانال":
        context.user_data["action"] = "signature"
        return await update.effective_message.reply_text("امضای پایانی را بفرستید (مثال: @xh1xbet).")
    if text == "🧹 حذف تبلیغات":
        current = db.setting("remove_ads", "1")
        db.set_setting("remove_ads", "0" if current == "1" else "1")
        return await update.effective_message.reply_text("حذف محافظه‌کارانه تبلیغات: " + ("روشن" if db.setting("remove_ads") == "1" else "خاموش"))
    if text == "🩺 سلامت و خطاها":
        logs = db.recent_logs()
        return await update.effective_message.reply_text("\n".join(f"{r['created_at']} [{r['level']}] {r['message']}" for r in logs) or "خطایی ثبت نشده.")
    if text == "💾 پشتیبان‌گیری":
        path = context.application.bot_data["config"].db_path
        tmp = Path(tempfile.gettempdir()) / "titan-backup.sqlite3"
        import sqlite3
        with sqlite3.connect(path) as src, sqlite3.connect(tmp) as dst: src.backup(dst)
        await update.effective_message.reply_document(tmp.open("rb"), filename="titan-backup.sqlite3")
        try: tmp.unlink()
        except OSError: pass
        return
    await update.effective_message.reply_text("گزینه ناشناخته است.")

async def text_action(update, context):
    action = context.user_data.get("action")
    if not action: return
    config, db, client = context.application.bot_data["config"], context.application.bot_data["db"], context.application.bot_data["client"]
    if not is_admin(update, config):
        context.user_data.pop("action", None); return
    value = (update.effective_message.text or "").strip()
    try:
        if action == "add_source":
            username, peer_id = await validate_source(client, value)
            db.add_source(username, peer_id)
            msg = f"منبع {username} بررسی و فعال شد."
        elif action == "remove_source":
            username = normalize_channel(value); db.remove_source(username); msg = f"منبع {username} حذف شد."
        elif action == "toggle_source":
            username = normalize_channel(value); result = db.toggle_source(username)
            msg = "منبع پیدا نشد." if result is None else f"{username}: {'روشن' if result else 'خاموش'}"
        elif action == "destination":
            dest = value if value.startswith("@") else normalize_channel(value)
            if not (dest.startswith("@") or dest.startswith("-100")): raise ValueError("مقصد نامعتبر است.")
            db.set_setting("destination", dest); msg = f"مقصد به {dest} تغییر کرد."
        elif action == "gemini":
            if value and len(value) < 20: raise ValueError("کلید کوتاه به نظر می‌رسد؛ مقدار بررسی شد و ذخیره نشد.")
            env_path = Path(__file__).resolve().parent.parent / ".env"
            lines = env_path.read_text().splitlines() if env_path.exists() else []
            lines = [line for line in lines if not line.startswith("GEMINI_API_KEY=")]
            lines.append("GEMINI_API_KEY=" + value)
            env_path.write_text("\n".join(lines) + "\n"); env_path.chmod(0o600)
            msg = "کلید ذخیره شد؛ برای اعمال قطعی آن سرویس را با titanctl restart راه‌اندازی مجدد کنید."
        elif action == "template":
            if value not in {"default", "original"}: raise ValueError("فقط default یا original مجاز است.")
            db.set_setting("template", value); msg = "قالب ذخیره شد."
        elif action == "signature":
            if len(value) > 80: raise ValueError("امضا بیش از حد طولانی است.")
            db.set_setting("signature", value); msg = "امضا ذخیره شد."
        else: msg = "عملیات ناشناخته."
        await update.effective_message.reply_text(msg)
    except Exception as exc:
        await update.effective_message.reply_text(f"انجام نشد: {type(exc).__name__}: {str(exc)[:200]}")
        db.log("WARNING", f"Admin action {action} failed: {type(exc).__name__}")
    finally:
        context.user_data.pop("action", None)
