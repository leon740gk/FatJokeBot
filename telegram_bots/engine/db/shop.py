"""What people bought for BP in /shop: `day` is a Kyiv date "YYYY-MM-DD", `detail` depends on the item."""


def buy(db, chat_id, user_id, item, price, day, detail=None):
    db.execute(
        "INSERT INTO Purchases (chat_id, telegram_id, item, price, day, detail) VALUES (?, ?, ?, ?, ?, ?)",
        (chat_id, user_id, item, price, day, detail),
    )


def spent(db, user_id):
    return db.fetch_one("SELECT COALESCE(SUM(price), 0) FROM Purchases WHERE telegram_id = ?", (user_id,))[0]


def has(db, chat_id, user_id, item, day=None, detail=None):
    """Whether the user bought the item in this chat, on that day and with that detail when they are given."""
    return bool(
        db.fetch_one(
            """
            SELECT 1 FROM Purchases WHERE chat_id = ? AND telegram_id = ? AND item = ?
            AND (? IS NULL OR day = ?) AND (? IS NULL OR detail = ?)
            """,
            (chat_id, user_id, item, day, day, detail, detail),
        )
    )


def buyers(db, chat_id, item, day=None, detail=None):
    """telegram_id of everyone who bought the item in this chat, on that day and with that detail when given."""
    rows = db.fetch_all(
        """
        SELECT DISTINCT telegram_id FROM Purchases WHERE chat_id = ? AND item = ?
        AND (? IS NULL OR day = ?) AND (? IS NULL OR detail = ?)
        """,
        (chat_id, item, day, day, detail, detail),
    )
    return {row[0] for row in rows}


def last_detail(db, user_id, item):
    """detail of the user's latest purchase of the item in any chat, or None; e.g. the title shown in /me."""
    row = db.fetch_one(
        "SELECT detail FROM Purchases WHERE telegram_id = ? AND item = ? ORDER BY id DESC LIMIT 1", (user_id, item)
    )
    return row[0] if row else None
