"""How many answers from Claude each person got: `day` is a Kyiv date "YYYY-MM-DD"."""


def add_request(db, chat_id, user_id, day):
    db.execute(
        """
        INSERT INTO AiRequests (chat_id, telegram_id, day, count) VALUES (?, ?, ?, 1)
        ON CONFLICT (chat_id, telegram_id, day) DO UPDATE SET count = count + 1
        """,
        (chat_id, user_id, day),
    )


def take_back_request(db, chat_id, user_id, day):
    db.execute(
        "UPDATE AiRequests SET count = count - 1 WHERE chat_id = ? AND telegram_id = ? AND day = ?",
        (chat_id, user_id, day),
    )


def requests_by(db, chat_id, user_id, day):
    return db.fetch_one(
        "SELECT COALESCE(SUM(count), 0) FROM AiRequests WHERE chat_id = ? AND telegram_id = ? AND day = ?",
        (chat_id, user_id, day),
    )[0]


def requests_in(db, chat_id, day):
    return db.fetch_one("SELECT COALESCE(SUM(count), 0) FROM AiRequests WHERE chat_id = ? AND day = ?", (chat_id, day))[
        0
    ]
