"""Claude answers /ask, a mention of the bot and a reply to it, in the main chat only."""

import logging
import re
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, ReplyParameters
from aiogram.utils.chat_action import ChatActionSender
from anthropic import AnthropicError

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import ai as ai_db
from telegram_bots.engine.db import chat_games as games_db
from telegram_bots.engine.scheduler import KYIV
from telegram_bots.engine.services.ai import EmptyAnswer, Refused, personal_tone, user_prompt
from telegram_bots.engine.services.people import display_name, is_person

logger = logging.getLogger(__name__)
# /ask, goes before the chat games: its text must not count as a guess of the riddle
router = Router(name="ai")
# mentions and replies, go after the chat games: an answer to a riddle is for them
talk_router = Router(name="ai_talk")


async def answer(message: Message, text):
    reply = ReplyParameters(message_id=message.message_id, allow_sending_without_reply=True)
    return await message.answer(text, reply_parameters=reply)


def limit_text(db, chat_id, user_id, day, settings):
    """What to say when the limit of the day is reached, None when it isn't."""
    personal, total = settings.ai_daily_limit, settings.ai_chat_daily_limit
    if personal and ai_db.requests_by(db, chat_id, user_id, day) >= personal:
        return kb.texts.ai_limit.format(limit=personal)
    if total and ai_db.requests_in(db, chat_id, day) >= total:
        return kb.texts.ai_chat_limit
    return None


def replied_to(message: Message):
    """(author, text) of the message this one replies to, or None."""
    replied = message.reply_to_message
    text = replied and (replied.text or replied.caption)
    if not text or not replied.from_user:
        return None
    own = replied.from_user.id == message.bot.id
    return (kb.ai_data.own_name if own else display_name(replied.from_user)), text


async def ask_claude(message: Message, question, db, settings, ai):
    if not is_person(message.from_user):
        await answer(message, kb.texts.anonymous_sender)
        return
    chat_id, user = message.chat.id, message.from_user
    now = datetime.now(KYIV)
    day = now.date().isoformat()
    over_limit = limit_text(db, chat_id, user.id, day, settings)
    if over_limit:
        await answer(message, over_limit)
        return
    # counted before the call, so a burst of messages can't slip past the limit
    ai_db.add_request(db, chat_id, user.id, day)
    author = display_name(user)
    history = ai.memory.before(chat_id, message.message_id)
    prompt = user_prompt(history, author, question, now, replied_to(message), personal_tone(user.username))
    try:
        async with ChatActionSender.typing(
            bot=message.bot, chat_id=chat_id, message_thread_id=message.message_thread_id
        ):
            text = await ai.answer(prompt)
    except Refused:
        await answer(message, kb.texts.ai_refused)
        return
    except (AnthropicError, EmptyAnswer) as error:
        logger.error("no answer from Claude: %s: %s", type(error).__name__, error)
        ai_db.take_back_request(db, chat_id, user.id, day)
        await answer(message, kb.texts.ai_failed)
        return
    sent = await answer(message, text)
    if (message.text or "").startswith("/"):
        # a command isn't in the memory yet, see ChatMemoryMiddleware
        ai.memory.add(chat_id, message.message_id, author, question)
    ai.memory.add_answer(chat_id, sent.message_id, text)


@router.message(Command("ask"))
async def ask_command(message: Message, command: CommandObject, db, settings, ai):
    if not ai or not ai.serves(message.chat.id):
        await message.answer(kb.texts.ai_off)
        return
    question = (command.args or "").strip()
    if not question and not replied_to(message):
        await message.answer(kb.texts.ai_how_to)
        return
    await ask_claude(message, question or kb.ai_data.about_replied, db, settings, ai)


def is_for_the_game(message: Message, db, ai):
    """Whether a reply to the bot is really for the question of the day, a riddle or an anonymous author."""
    chat_id, replied_id = message.chat.id, message.reply_to_message.message_id
    if ai.memory.is_answer(chat_id, replied_id):
        return False
    return bool(
        games_db.open_riddle(db, chat_id)
        or games_db.daily_question_id(db, chat_id, replied_id)
        or games_db.is_anon(db, chat_id, replied_id)
    )


async def addressed_to_bot(message: Message, db, ai):
    if not ai or not ai.serves(message.chat.id) or message.text.startswith("/"):
        return False
    username = (await message.bot.me()).username
    if re.search(rf"@{re.escape(username)}\b", message.text, re.IGNORECASE):
        return True
    replied = message.reply_to_message
    if not replied or not replied.from_user or replied.from_user.id != message.bot.id:
        return False
    return not is_for_the_game(message, db, ai)


@talk_router.message(F.text, addressed_to_bot)
async def talk(message: Message, db, settings, ai):
    await ask_claude(message, message.text, db, settings, ai)
