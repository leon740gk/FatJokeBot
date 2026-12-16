"""/shop: BP buy a roast by Claude, a title in /me, a shield from the fatty of the day and a vote in /who."""

import logging
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, ReplyParameters
from aiogram.utils.chat_action import ChatActionSender
from anthropic import AnthropicError

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import ai as ai_db
from telegram_bots.engine.db import chat_log as chat_log_db
from telegram_bots.engine.db import fat_days as fat_days_db
from telegram_bots.engine.db import shop as shop_db
from telegram_bots.engine.db import who_polls as who_db
from telegram_bots.engine.handlers.ai import limit_text
from telegram_bots.engine.handlers.duel import find_opponent
from telegram_bots.engine.scheduler import KYIV
from telegram_bots.engine.services import achievements, shop
from telegram_bots.engine.services.ai import EmptyAnswer, Refused, personal_tone, roast_prompt
from telegram_bots.engine.services.people import display_name, is_person

logger = logging.getLogger(__name__)
router = Router(name="shop")


def today():
    return datetime.now(KYIV).date().isoformat()


def balance(db, user_id):
    return achievements.battle_points(db, user_id)


@router.message(Command("shop"))
async def shop_command(message: Message, db):
    if not is_person(message.from_user):
        await message.answer(kb.texts.anonymous_sender)
        return
    await message.answer(shop.format_shop(balance(db, message.from_user.id)))


async def buyer_or_refusal(message: Message, db, item):
    """The buyer when they are a person with enough BP; otherwise says why not and returns None."""
    if not is_person(message.from_user):
        await message.answer(kb.texts.anonymous_sender)
        return None
    error = shop.check_price(item, balance(db, message.from_user.id))
    if error:
        await message.answer(error)
        return None
    return message.from_user


@router.message(Command("title"))
async def title_command(message: Message, command: CommandObject, db):
    if not command.args:
        await message.answer(kb.texts.title_how_to.format(price=shop.PRICES[shop.TITLE], length=shop.TITLE_LENGTH))
        return
    title = shop.clean_title(command.args)
    if not title:
        await message.answer(kb.texts.title_bad.format(length=shop.TITLE_LENGTH))
        return
    user = await buyer_or_refusal(message, db, shop.TITLE)
    if not user:
        return
    shop_db.buy(db, message.chat.id, user.id, shop.TITLE, shop.PRICES[shop.TITLE], today(), title)
    await message.answer(kb.texts.title_bought.format(who=display_name(user), title=title))


@router.message(Command("shield"))
async def shield_command(message: Message, db):
    chat_id, day = message.chat.id, today()
    if fat_days_db.get_winner(db, chat_id, day):
        await message.answer(kb.texts.shield_too_late)
        return
    if is_person(message.from_user) and shop_db.has(db, chat_id, message.from_user.id, shop.SHIELD, day=day):
        await message.answer(kb.texts.shield_already)
        return
    user = await buyer_or_refusal(message, db, shop.SHIELD)
    if not user:
        return
    shop_db.buy(db, chat_id, user.id, shop.SHIELD, shop.PRICES[shop.SHIELD], day)
    await message.answer(kb.texts.shield_bought.format(who=display_name(user)))


@router.message(Command("bribe"))
async def bribe_command(message: Message, db):
    chat_id = message.chat.id
    poll = who_db.open_options(db, chat_id)
    if not poll:
        await message.answer(kb.texts.bribe_no_poll)
        return
    poll_id, options = poll
    user_id = message.from_user.id
    if user_id not in {option[0] for option in options}:
        await message.answer(kb.texts.bribe_not_option)
        return
    if shop_db.has(db, chat_id, user_id, shop.BRIBE, detail=str(poll_id)):
        await message.answer(kb.texts.bribe_already)
        return
    user = await buyer_or_refusal(message, db, shop.BRIBE)
    if not user:
        return
    shop_db.buy(db, chat_id, user.id, shop.BRIBE, shop.PRICES[shop.BRIBE], today(), str(poll_id))
    await message.answer(
        kb.texts.bribe_bought.format(who=display_name(user)),
        reply_parameters=ReplyParameters(message_id=poll_id, allow_sending_without_reply=True),
    )


@router.message(Command("roast"))
async def roast_command(message: Message, command: CommandObject, db, settings, ai):
    chat_id = message.chat.id
    if not ai or not ai.serves(chat_id):
        await message.answer(kb.texts.ai_off)
        return
    target, _ = find_opponent(message, db, (command.args or "").split())
    if not target:
        await message.answer(kb.texts.roast_how_to.format(price=shop.PRICES[shop.ROAST]))
        return
    user = await buyer_or_refusal(message, db, shop.ROAST)
    if not user:
        return
    target_id, target_name, target_username = target
    messages = chat_log_db.by_user(db, chat_id, target_id, shop.ROAST_MESSAGES)
    if not messages:
        await message.answer(kb.texts.roast_nothing.format(name=target_name))
        return
    now = datetime.now(KYIV)
    day = now.date().isoformat()
    over_limit = limit_text(db, chat_id, user.id, day, settings)
    if over_limit:
        await message.answer(over_limit)
        return
    ai_db.add_request(db, chat_id, user.id, day)
    prompt = roast_prompt(display_name(user), target_name, messages, now, personal_tone(target_username))
    try:
        async with ChatActionSender.typing(
            bot=message.bot, chat_id=chat_id, message_thread_id=message.message_thread_id
        ):
            text = await ai.answer(prompt)
    except Refused:
        await message.answer(kb.texts.ai_refused)
        return
    except (AnthropicError, EmptyAnswer) as error:
        logger.error("no roast from Claude: %s: %s", type(error).__name__, error)
        ai_db.take_back_request(db, chat_id, user.id, day)
        await message.answer(kb.texts.ai_failed)
        return
    # paid only for a roast that came
    shop_db.buy(db, chat_id, user.id, shop.ROAST, shop.PRICES[shop.ROAST], day, str(target_id))
    sent = await message.answer(text, reply_parameters=ReplyParameters(message_id=message.message_id))
    ai.memory.add_answer(chat_id, sent.message_id, text)
