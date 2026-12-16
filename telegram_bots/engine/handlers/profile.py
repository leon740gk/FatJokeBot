from datetime import datetime

from aiogram import Router
from aiogram.enums import ChatType
from aiogram.filters import Command
from aiogram.types import Message

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import achievements as achievements_db
from telegram_bots.engine.db import shop as shop_db
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.scheduler import KYIV
from telegram_bots.engine.services import achievements, monthly, shop, weekly
from telegram_bots.engine.services.people import is_person

router = Router(name="profile")


@router.message(Command("me"))
async def me_command(message: Message, db):
    # a reply shows the profile of whoever wrote the replied message
    replied = message.reply_to_message
    target = replied.from_user if replied and replied.from_user and is_person(replied.from_user) else message.from_user
    if not is_person(target):
        await message.answer(kb.texts.anonymous_sender)
        return
    users_db.register(db, target)
    iq_level, name = users_db.get_iq_and_name(db, target.id)
    text = achievements.format_profile(
        name,
        iq_level,
        achievements.battle_points(db, target.id),
        achievements.collect(db, target.id),
        achievements_db.unlocked(db, target.id),
        shop_db.last_detail(db, target.id, shop.TITLE),
    )
    await message.answer(text)


@router.message(Command("ranks"))
async def ranks_command(message: Message, db):
    rows = [(name, achievements.battle_points(db, user_id)) for user_id, name in users_db.get_members(db)]
    await message.answer(achievements.format_ranks(rows))


@router.message(Command("week"))
async def week_command(message: Message, db):
    # the same summary the bot sends on Sundays, for the last 7 days up to now
    await message.answer(weekly.format_week(weekly.collect(db, message.chat.id, datetime.now(KYIV).date())))


@router.message(Command("month"))
async def month_command(message: Message, db, settings):
    # admins are out of the giveaway: those of this chat, or of the main chat when asked in private
    chat_id = settings.main_chat_id if message.chat.type == ChatType.PRIVATE else message.chat.id
    excluded = await monthly.admin_ids(message.bot, chat_id) if chat_id else set()
    month = monthly.today_in_kyiv()
    await message.answer(monthly.format_current(month, monthly.standings(db, month, excluded=excluded)))
