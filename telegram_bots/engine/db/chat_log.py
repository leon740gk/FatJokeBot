"""The group's messages of the last days, for the evening chronicle and the roasts by Claude; `sent_at` is UTC."""

# how long messages are kept; the chronicle needs one day, a roast looks a bit further back
KEEP_DAYS = 3


def add(db, chat_id, message_id, user_id, name, username, text):
    db.execute(
        "INSERT INTO ChatLog (chat_id, message_id, telegram_id, name, username, text) VALUES (?, ?, ?, ?, ?, ?)",
        (chat_id, message_id, user_id, name, username, text),
    )


def since(db, chat_id, start):
    """(sent_at, name, username, text) of the messages from `start` ("YYYY-MM-DD HH:MM:SS" UTC) on."""
    return db.fetch_all(
        "SELECT sent_at, name, username, text FROM ChatLog WHERE chat_id = ? AND sent_at >= ? ORDER BY id",
        (chat_id, start),
    )


def by_user(db, chat_id, user_id, limit):
    """Texts of the user's last `limit` messages, oldest first."""
    rows = db.fetch_all(
        "SELECT text FROM ChatLog WHERE chat_id = ? AND telegram_id = ? ORDER BY id DESC LIMIT ?",
        (chat_id, user_id, limit),
    )
    return [row[0] for row in reversed(rows)]


def forget_old(db, days=KEEP_DAYS):
    db.execute("DELETE FROM ChatLog WHERE sent_at < datetime('now', ?)", (f"-{days} days",))
