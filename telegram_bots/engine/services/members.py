from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.services.people import mention
from telegram_bots.engine.services.words import plural

KYIV = ZoneInfo("Europe/Kyiv")
MAX_DAYS = 365


def utc_text(moment):
    """A datetime as SQLite's CURRENT_TIMESTAMP writes it, in UTC."""
    return moment.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")


IN_CHAT_STATUSES = (ChatMemberStatus.CREATOR, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER)


def left_on(left_at):
    """The Kyiv date "DD.MM" of a UTC left_at."""
    moment = datetime.strptime(left_at, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC).astimezone(KYIV)
    return f"{moment:%d.%m}"


def gone_line(user_id, name, username, left_at):
    line = f"• {mention(name, username)} — {user_id}"
    return line + kb.texts.members_left_on.format(date=left_on(left_at)) if left_at else line


def by_leaving(gone):
    """The latest to leave first, those without a date at the end."""
    return sorted(gone, key=lambda person: person[3] or "", reverse=True)


def format_members(present, gone):
    """present is a list of (telegram_id, name, username), gone of (telegram_id, name, username, left_at)."""
    lines = [kb.texts.members_present.format(count=len(present))]
    lines += [f"• {mention(name, username)} — {user_id}" for user_id, name, username in present]
    if gone:
        lines.append(kb.texts.members_gone.format(count=len(gone)))
        lines += [gone_line(*person) for person in by_leaving(gone)]
    lines.append(kb.texts.members_footer)
    return "\n".join(lines)


def format_recently_gone(gone, days, now):
    """Only those who left in the last `days` days; gone as in format_members, now is aware."""
    start = utc_text(now - timedelta(days=days))
    recent = [person for person in by_leaving(gone) if person[3] and person[3] >= start]
    day_word = plural(days, *kb.texts.day_forms)
    if not recent:
        return kb.texts.members_none_gone.format(days=days, day_word=day_word)
    lines = [kb.texts.members_gone_days.format(days=days, day_word=day_word, count=len(recent))]
    lines += [gone_line(*person) for person in recent]
    return "\n".join(lines)


async def check_member(bot, chat_id, user_id, db):
    """Asks Telegram whether the user is in the chat, refreshing their name and username on the way."""
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except TelegramBadRequest:
        # Telegram doesn't know this user in the chat at all, e.g. a deleted account
        return False
    users_db.update_profile(db, member.user)
    # a restricted (muted) member is still in the chat
    return member.status in IN_CHAT_STATUSES or getattr(member, "is_member", False)


async def present_members(bot, db, chat_id):
    """(telegram_id, name, username) of the members, asking Telegram about each; marks those gone as left.

    A leave can slip past the bot, e.g. while it was down, and the person would stay in its games."""
    present = []
    for user_id, _, _ in users_db.get_member_profiles(db):
        if await check_member(bot, chat_id, user_id, db):
            present.append(users_db.get_profile(db, user_id))
        else:
            users_db.set_in_chat(db, user_id, False)
    return present
