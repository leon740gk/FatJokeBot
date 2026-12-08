"""XP earned in a span of time, for the monthly summary.

Timestamps are UTC "YYYY-MM-DD HH:MM:SS" as SQLite writes them, `start` included and `end` not;
Duels.started_at is a Unix time, so duels go by `start_ts` and `end_ts`. Bets are left out on purpose:
a stake moves XP from one player to another, and the monthly prize is for XP earned.
"""


def earned(db, start, end, start_ts, end_ts):
    """(telegram_id, XP) of everyone who earned something, achievements as a count (the XP is set in services)."""
    return db.fetch_all(
        """
        SELECT telegram_id, SUM(points), SUM(achievements) FROM (
            SELECT taken_by AS telegram_id, points, 0 AS achievements FROM Loot
            WHERE taken_by IS NOT NULL AND taken_at >= :start AND taken_at < :end
            UNION ALL
            SELECT winner, points, 0 FROM Duels
            WHERE winner IS NOT NULL AND started_at >= :start_ts AND started_at < :end_ts
            UNION ALL
            SELECT solved_by, points, 0 FROM Riddles
            WHERE solved_by IS NOT NULL AND closed_at >= :start AND closed_at < :end
            UNION ALL
            SELECT telegram_id, points, 0 FROM DailyAnswers
            WHERE answered_at >= :start AND answered_at < :end
            UNION ALL
            SELECT telegram_id, 0, 1 FROM Achievements
            WHERE unlocked_at >= :start AND unlocked_at < :end
        )
        GROUP BY telegram_id
        """,
        {"start": start, "end": end, "start_ts": start_ts, "end_ts": end_ts},
    )
