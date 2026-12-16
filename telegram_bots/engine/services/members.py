from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.services.people import mention

IN_CHAT_STATUSES = (ChatMemberStatus.CREATOR, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER)


def format_members(present, gone):
    """present and gone are lists of (telegram_id, name, username)."""
    lines = [kb.texts.members_present.format(count=len(present))]
    lines += [f"• {mention(name, username)} — {user_id}" for user_id, name, username in present]
    if gone:
        lines.append(kb.texts.members_gone.format(count=len(gone)))
        lines += [f"• {mention(name, username)} — {user_id}" for user_id, name, username in gone]
    lines.append(kb.texts.members_footer)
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
