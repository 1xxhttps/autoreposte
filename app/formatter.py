from __future__ import annotations
import re
from html import escape
from urllib.parse import urlparse

# Conservative cleanup: remove clear standalone promo links/codes; preserve ambiguous text.
URL_RE = re.compile(r"https?://\S+|(?:www\.)\S+", re.I)
PROMO_RE = re.compile(r"(?im)^\s*(?:promo(?:tion)?\s*code|use\s+code|referral\s+code|join\s+our\s+vip|sign\s+up\s+bonus)\s*[:\-].*$")
TRACKING_RE = re.compile(r"(?i)\b(?:ref|referral|invite|promo|coupon|discount)[=_:-][A-Za-z0-9_-]+\b")

def clean_caption(text: str, remove_ads: bool = True) -> str:
    text = (text or "").replace("\x00", "")
    if not remove_ads:
        return text.strip()
    lines = text.splitlines()
    kept = []
    for line in lines:
        if PROMO_RE.match(line.strip()):
            continue
        # Drop a URL-only line; URLs embedded in a meaningful line are removed only if clearly tracking.
        if line.strip() and URL_RE.fullmatch(line.strip()):
            continue
        line = TRACKING_RE.sub("", line)
        kept.append(line)
    result = "\n".join(kept)
    # Remove obvious standalone channel/referral links, never remove match/market content.
    result = re.sub(r"(?im)^\s*(?:join|follow)\s+(?:us\s+)?(?:on\s+)?(?:telegram|our channel)\b.*$", "", result)
    return re.sub(r"\n{3,}", "\n\n", result).strip()

def classify_result(text: str) -> str:
    t = (text or "").lower()
    win = bool(re.search(r"\b(?:won|winner|winning|win|green|settled\s+won)\b|برد", t))
    loss = bool(re.search(r"\b(?:lost|loser|losing|loss|red|settled\s+lost)\b|باخت", t))
    return "unknown" if win == loss else ("win" if win else "loss")

def format_post(text: str, source: str, signature: str = "@xh1xbet", template: str = "default", remove_ads: bool = True) -> str:
    body = clean_caption(text, remove_ads)
    if not body:
        body = "New update"
    # Preserve source wording; no inferred match, market, selection, or odds.
    if template == "original":
        parts = [body]
    else:
        parts = ["⚽ TITAN | FOOTBALL SIGNAL", "", body]
    parts += ["", "━━━━━━━━━━━━━━", f"📡 CHANNEL: {signature}"]
    # Telegram caption max is 1024 characters; sendMessage supports more, caller handles media separately.
    return "\n".join(parts)[:4096]

def telegram_html(text: str) -> str:
    return escape(text, quote=False)
