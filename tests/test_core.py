from pathlib import Path
from app.database import Database
from app.formatter import clean_caption, format_post, classify_result
from app.security import normalize_channel

def test_clean_caption_removes_clear_ads_but_keeps_signal():
    text = "Arsenal vs Chelsea\nMarket: Over 2.5\nOdds: 1.80\nPromo code: BONUS\nhttps://t.me/joinchat/abc"
    out = clean_caption(text)
    assert "Arsenal vs Chelsea" in out
    assert "Over 2.5" in out and "1.80" in out
    assert "BONUS" not in out

def test_formatter_signature():
    out = format_post("Team A vs Team B", "@source", "@xh1xbet")
    assert "Team A vs Team B" in out
    assert out.endswith("📡 CHANNEL: @xh1xbet")

def test_result_classification_ambiguous():
    assert classify_result("match result pending") == "unknown"
    assert classify_result("WIN") == "win"
    assert classify_result("LOST") == "loss"
    assert classify_result("WIN but LOST") == "unknown"

def test_database_dedupe_and_stats(tmp_path):
    db = Database(tmp_path / "test.sqlite3", "UTC")
    assert db.mark_processed("@src", 1)
    assert not db.mark_processed("@src", 1)
    db.publication("@src", 1, 100, result="win")
    db.publication("@src", 2, 101, result="loss")
    stats = db.daily_stats()
    assert stats["total"] == 2
    assert stats["wins"] == 1 and stats["losses"] == 1
    assert stats["win_rate"] == 50

def test_channel_normalization():
    assert normalize_channel("https://t.me/abcde") == "@abcde"
    try:
        normalize_channel("https://evil.example/abcde")
    except ValueError:
        pass
    else:
        assert False
