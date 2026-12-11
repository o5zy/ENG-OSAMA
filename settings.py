import sqlite3
from pathlib import Path
BASE = Path(__file__).resolve().parent
DB = BASE / "data" / "bot.db"

def get_language(user_id, db=DB):
    db.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS preferences (user_id INTEGER PRIMARY KEY, lang TEXT NOT NULL)")
        row = conn.execute("SELECT lang FROM preferences WHERE user_id=?", (user_id,)).fetchone()
    return row[0] if row and row[0] in ("ar","en") else "ar"

def set_language(user_id, lang, db=DB):
    if lang not in ("ar","en"):
        raise ValueError("Unsupported language")
    get_language(user_id,db)
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO preferences VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang",(user_id,lang))

def load_token():
    import os
    return os.getenv("BOT_TOKEN","").strip() or (BASE / ".bot-token").read_text(encoding="utf-8").strip()
