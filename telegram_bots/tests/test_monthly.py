"""The monthly XP standings of ServoSkull: the top 3 of the past month on the 1st, /month for the month so far."""

import asyncio
from datetime import UTC, date, datetime

import pytest

from telegram_bots.engine import content
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.scheduler import create_scheduler, monthly_summary
from telegram_bots.engine.services import monthly
from telegram_bots.tests.fake_telegram import CHAT, feed, sent_texts, text_update, user

OWNER = 1  # the chat owner in FakeSession's admin list


@pytest.fixture(autouse=True)
def servo_skull(monkeypatch):
    content.activate("servo_skull")
    # the bot posts on 1 December, about November
    monkeypatch.setattr(monthly, "today_in_kyiv", lambda: date(2026, 12, 1))
    yield
    content.activate(content.DEFAULT_BOT)


def loot(db, user_id, points, taken_at):
    message_id = db.fetch_one("SELECT COUNT(*) FROM Loot")[0] + 1
    db.execute(
        "INSERT INTO Loot (chat_id, message_id, kind, points, taken_by, taken_at) VALUES (?, ?, 'common', ?, ?, ?)",
        (CHAT.id, message_id, points, user_id, taken_at),
    )


def utc_ts(*args):
    return datetime(*args, tzinfo=UTC).timestamp()


@pytest.fixture
def november(db):
    """Kyiv is UTC+2 in winter: November there is from 2026-10-31 22:00 to 2026-11-30 22:00 UTC."""
    for user_id, name in (
        (OWNER, "Owner"),
        (7, "Alex"),
        (8, "Bob"),
        (9, "Cat"),
        (10, "Dan"),
        (11, "Eve"),
        (12, "Gone"),
    ):
        users_db.register(db, user(user_id, name))
    users_db.set_in_chat(db, 12, False)

    loot(db, OWNER, 100, "2026-11-10 10:00:00")  # an admin, out of the giveaway
    loot(db, 7, 30, "2026-11-10 10:00:00")
    db.execute(
        "INSERT INTO Achievements (telegram_id, code, unlocked_at) VALUES (7, 'first_blood', '2026-11-05 12:00:00')"
    )
    loot(db, 7, 500, "2026-10-31 21:59:59")  # 23:59 on 31 October in Kyiv
    db.execute(
        "INSERT INTO Duels (chat_id, challenger, opponent, status, started_at, winner, points)"
        " VALUES (?, 8, 9, 'finished', ?, 8, 10)",
        (CHAT.id, utc_ts(2026, 11, 15, 18)),
    )
    db.execute(
        "INSERT INTO Riddles (chat_id, message_id, number, started_at, solved_by, points, closed_at)"
        " VALUES (?, 1, 1, 0, 8, 30, '2026-11-20 15:00:00')",
        (CHAT.id,),
    )
    db.execute(
        "INSERT INTO DailyAnswers (question_id, telegram_id, points, answered_at)"
        " VALUES (1, 9, 30, '2026-11-30 21:59:59')"
    )
    loot(db, 10, 30, "2026-11-01 08:00:00")
    loot(db, 11, 10, "2026-11-02 08:00:00")
    loot(db, 11, 100, "2026-11-30 22:00:00")  # already 1 December in Kyiv
    db.execute("INSERT INTO DuelBets (duel_id, telegram_id, side, amount, payout) VALUES (1, 11, 1, 50, 1000)")
    loot(db, 12, 200, "2026-11-10 10:00:00")  # left the chat


def test_places_share_a_tie_and_skip_the_next():
    rows = [("A", 50), ("B", 40), ("C", 40), ("D", 30), ("E", 30)]
    assert monthly.with_places(rows) == [(1, "A", 50), (2, "B", 40), (2, "C", 40), (4, "D", 30), (4, "E", 30)]
    assert [name for _, name, _ in monthly.winners(rows)] == ["A", "B", "C"]
    assert [name for _, name, _ in monthly.winners([("A", 5), ("B", 4), ("C", 3), ("D", 3)])] == list("ABCD")


def test_month_bounds():
    assert monthly.previous_month(date(2026, 12, 1)) == date(2026, 11, 1)
    assert monthly.previous_month(date(2027, 1, 1)) == date(2026, 12, 1)
    assert monthly.next_month(date(2026, 12, 15)) == date(2027, 1, 1)


def test_standings_count_only_what_was_earned_that_month(db, november):
    assert monthly.standings(db, date(2026, 11, 1), excluded={OWNER}) == [
        ("Alex", 50),  # 30 loot + an achievement, not the October loot
        ("Bob", 40),  # a duel and a riddle
        ("Cat", 30),  # the question of the day a minute before midnight
        ("Dan", 30),
        ("Eve", 10),  # no bet winnings, no December loot
    ]
    # the total XP is untouched
    assert ("Owner", 100) in monthly.standings(db, date(2026, 11, 1))


def test_summary_on_the_first_shows_the_top_3_without_admins(db, bot, november):
    asyncio.run(monthly_summary(bot, db, chat_id=CHAT.id))
    text = sent_texts(bot)[-1]
    assert text.startswith("🏆 Підсумки місяця: листопад 2026")
    assert "🥇 Alex — 50 XP\n🥈 Bob — 40 XP\n🥉 Cat — 30 XP\n🥉 Dan — 30 XP" in text
    assert "Eve" not in text and "Owner" not in text and "Gone" not in text


def test_quiet_month(db, bot):
    asyncio.run(monthly_summary(bot, db, chat_id=CHAT.id))
    assert "ніхто не заробив XP" in sent_texts(bot)[-1]


def test_month_command_shows_the_month_so_far(db, bot, dispatcher, november):
    feed(dispatcher, bot, **text_update(user(7, "Alex"), "/month"))
    text = sent_texts(bot)[-1]
    assert text.startswith("📈 Рейтинг місяця: грудень 2026")
    assert "🥇 Eve — 100 XP" in text and "Alex" not in text


def test_scheduled_on_the_first_at_noon(db, bot):
    scheduler = create_scheduler(bot, db, CHAT.id, monthly_summary_enabled=True)
    job = next(job for job in scheduler.get_jobs() if job.func.__name__ == "monthly_summary")
    assert str(job.trigger) == "cron[day='1', hour='12', minute='0']"
