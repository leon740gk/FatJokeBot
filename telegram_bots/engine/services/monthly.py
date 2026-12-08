"""The monthly XP standings: on the 1st the top 3 of the past month for the giveaway, /month for the month so far.

Nothing is reset: the XP of a month is summed from the dated events of that month, so a new month starts at zero
by itself, while the total XP and the ranks stay. Chat admins run the giveaway, so they are not in the standings.
"""

import logging
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramAPIError

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import monthly as monthly_db
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.services.achievements import ACHIEVEMENT_BP

logger = logging.getLogger(__name__)
KYIV = ZoneInfo("Europe/Kyiv")
MEDALS = ["🥇", "🥈", "🥉"]
TOP = 3


def first_day(day):
    return day.replace(day=1)


def next_month(day):
    """The 1st of the month after `day`."""
    return (first_day(day) + timedelta(days=32)).replace(day=1)


def previous_month(day):
    """The 1st of the month before `day`."""
    return first_day(first_day(day) - timedelta(days=1))


def _kyiv_midnight(day):
    return datetime(day.year, day.month, day.day, tzinfo=KYIV).astimezone(UTC)


def standings(db, month, until=None, excluded=()):
    """(name, XP) of the chat members who earned XP from the 1st of `month` (Kyiv time) up to `until`
    (a UTC datetime, the end of the month by default), the best first; `excluded` are telegram ids."""
    start = _kyiv_midnight(first_day(month))
    end = until or _kyiv_midnight(next_month(month))
    rows = monthly_db.earned(
        db, f"{start:%Y-%m-%d %H:%M:%S}", f"{end:%Y-%m-%d %H:%M:%S}", start.timestamp(), end.timestamp()
    )
    points = {user_id: xp + ACHIEVEMENT_BP * achievements for user_id, xp, achievements in rows}
    excluded = set(excluded)
    result = [
        (name, points[user_id])
        for user_id, name in users_db.get_members(db)
        if user_id not in excluded and points.get(user_id, 0) > 0
    ]
    return sorted(result, key=lambda row: -row[1])


def with_places(rows):
    """(place, name, XP) for rows sorted by XP: the same XP, the same place, and the next place skips (1, 1, 3)."""
    places = []
    for index, (name, points) in enumerate(rows):
        place = places[-1][0] if places and places[-1][2] == points else index + 1
        places.append((place, name, points))
    return places


def winners(rows):
    """Everyone in the first three places: a tie for 3rd shows all who share it."""
    return [row for row in with_places(rows) if row[0] <= TOP]


def month_name(month):
    return f"{kb.texts.month_names[month.month - 1]} {month.year}"


def _line(place, name, points):
    marker = MEDALS[place - 1] if place <= len(MEDALS) else f"{place}."
    return f"{marker} {name} — {points} {kb.theme_data.points}"


def format_summary(month, rows):
    """The post on the 1st: the top 3 of `month`."""
    texts = kb.texts
    lines = [texts.month_summary_title.format(month=month_name(month))]
    top = winners(rows)
    if not top:
        lines += ["", texts.month_summary_empty]
    else:
        lines += [""] + [_line(*row) for row in top]
        lines += ["", texts.month_summary_footer]
    return "\n".join(lines)


def format_current(month, rows):
    """/month: everyone's XP this month so far."""
    texts = kb.texts
    lines = [texts.month_current_title.format(month=month_name(month))]
    if not rows:
        lines += ["", texts.month_current_empty]
    else:
        lines += [""] + [_line(*row) for row in with_places(rows)]
    lines += ["", texts.month_current_footer]
    return "\n".join(lines)


async def admin_ids(bot, chat_id):
    """Telegram ids of the chat's admins, owner included; empty if Telegram doesn't tell."""
    try:
        admins = await bot.get_chat_administrators(chat_id)
    except TelegramAPIError as error:
        logger.warning("can't get admins of chat %s for the monthly standings: %s", chat_id, error)
        return set()
    return {member.user.id for member in admins}


def today_in_kyiv():
    return datetime.now(KYIV).date()
