"""/predict: bets on anything in the chat's life. `outcome` is "yes", "no" or "cancelled", NULL while open;
`side` of a bet is 1 for "it comes true" and 0 for "it doesn't", `payout` stays NULL until it is settled."""


def create(db, chat_id, author, text):
    db.execute("INSERT INTO Predictions (chat_id, author, text) VALUES (?, ?, ?)", (chat_id, author, text))
    return db.fetch_one("SELECT last_insert_rowid()")[0]


def set_message(db, prediction_id, message_id):
    db.execute("UPDATE Predictions SET message_id = ? WHERE id = ?", (message_id, prediction_id))


def get(db, prediction_id):
    """(id, chat_id, message_id, author, text, created_at, outcome) or None."""
    return db.fetch_one(
        "SELECT id, chat_id, message_id, author, text, created_at, outcome FROM Predictions WHERE id = ?",
        (prediction_id,),
    )


def minutes_open(db, prediction_id):
    return db.fetch_one(
        "SELECT (julianday('now') - julianday(created_at)) * 24 * 60 FROM Predictions WHERE id = ?", (prediction_id,)
    )[0]


def resolve(db, prediction_id, outcome):
    """Returns False if it was resolved already, e.g. two presses at once."""
    changed = db.execute(
        "UPDATE Predictions SET outcome = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ? AND outcome IS NULL",
        (outcome, prediction_id),
    )
    return changed == 1


def stale(db, days):
    """id of the predictions still open after `days` days."""
    rows = db.fetch_all(
        "SELECT id FROM Predictions WHERE outcome IS NULL AND created_at <= datetime('now', ?)", (f"-{days} days",)
    )
    return [row[0] for row in rows]


def get_bet(db, prediction_id, user_id):
    """(side, amount) of the user's bet, or None."""
    return db.fetch_one(
        "SELECT side, amount FROM PredictionBets WHERE prediction_id = ? AND telegram_id = ?", (prediction_id, user_id)
    )


def add_bet(db, prediction_id, user_id, side, amount):
    db.execute(
        """
        INSERT INTO PredictionBets (prediction_id, telegram_id, side, amount) VALUES (?, ?, ?, ?)
        ON CONFLICT (prediction_id, telegram_id) DO UPDATE SET amount = amount + excluded.amount
        """,
        (prediction_id, user_id, side, amount),
    )


def bets(db, prediction_id):
    """(telegram_id, side, amount) of every bet."""
    return db.fetch_all(
        "SELECT telegram_id, side, amount FROM PredictionBets WHERE prediction_id = ? ORDER BY rowid", (prediction_id,)
    )


def settle(db, prediction_id, payouts):
    """payouts: {telegram_id: BP returned, the stake included}; only unsettled bets change."""
    for user_id, payout in payouts.items():
        db.execute(
            "UPDATE PredictionBets SET payout = ? WHERE prediction_id = ? AND telegram_id = ? AND payout IS NULL",
            (payout, prediction_id, user_id),
        )


def balance_change(db, user_id):
    """Payouts minus stakes; a stake leaves the balance as soon as it is made."""
    return db.fetch_one(
        "SELECT COALESCE(SUM(COALESCE(payout, 0) - amount), 0) FROM PredictionBets WHERE telegram_id = ?", (user_id,)
    )[0]
