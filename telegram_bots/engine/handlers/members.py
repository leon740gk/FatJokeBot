import logging
from datetime import UTC, datetime

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import JOIN_TRANSITION, LEAVE_TRANSITION, ChatMemberUpdatedFilter, Command, CommandObject
from aiogram.types import ChatMemberUpdated, Message

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.handlers.commands import is_chat_admin
from telegram_bots.engine.services.members import MAX_DAYS, check_member, format_members, format_recently_gone
from telegram_bots.engine.services.people import is_person

logger = logging.getLogger(__name__)
router = Router(name="members")


def joined(db, user):
    if not is_person(user):
        return
    users_db.register(db, user)
    users_db.update_profile(db, user)
    users_db.set_in_chat(db, user.id, True)
    logger.info("user %s joined", user.id)


def left(db, user):
    users_db.set_in_chat(db, user.id, False)
    logger.info("user %s left", user.id)


# service messages "X joined" / "X left" come to every bot in the group;
# chat_member updates also come when those messages are hidden, but only to an admin bot
@router.message(F.new_chat_members)
async def new_members_message(message: Message, db):
    for user in message.new_chat_members:
        joined(db, user)


@router.message(F.left_chat_member)
async def left_member_message(message: Message, db):
    left(db, message.left_chat_member)


@router.chat_member(ChatMemberUpdatedFilter(JOIN_TRANSITION))
async def member_joined(event: ChatMemberUpdated, db):
    joined(db, event.new_chat_member.user)


@router.chat_member(ChatMemberUpdatedFilter(LEAVE_TRANSITION))
async def member_left(event: ChatMemberUpdated, db):
    left(db, event.new_chat_member.user)


@router.message(Command("members"))
async def members_command(message: Message, command: CommandObject, db):
    if message.chat.type == ChatType.PRIVATE:
        await message.answer(kb.texts.group_only)
        return
    if not await is_chat_admin(message):
        await message.answer(kb.texts.members_admins_only)
        return
    # "/members 3": only those who left in the last 3 days
    args = (command.args or "").strip()
    days = int(args) if args.isdigit() and 0 < int(args) <= MAX_DAYS else None
    if args and not days:
        await message.answer(kb.texts.members_how_to.format(max=MAX_DAYS))
        return
    present, gone = [], []
    for user_id in users_db.get_all_ids(db):
        in_chat = await check_member(message.bot, message.chat.id, user_id, db)
        users_db.set_in_chat(db, user_id, in_chat)
        if in_chat:
            present.append(users_db.get_profile(db, user_id))
        else:
            gone.append((*users_db.get_profile(db, user_id), users_db.get_left_at(db, user_id)))
    if days:
        await message.answer(format_recently_gone(gone, days, datetime.now(UTC)))
    else:
        await message.answer(format_members(present, gone))
