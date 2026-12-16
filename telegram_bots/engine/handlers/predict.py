"""/predict: a bet of the whole chat on something from its life, the author says how it ended."""

from aiogram import F, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import predictions as predictions_db
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.scheduler import build_keyboard, finish_prediction, prediction_names
from telegram_bots.engine.services import achievements, predictions
from telegram_bots.engine.services.people import display_name, is_person
from telegram_bots.engine.services.quiz import RenderedQuestion

router = Router(name="predict")


def keyboard(prediction_id):
    return build_keyboard(RenderedQuestion("", predictions.open_rows(prediction_id)))


@router.message(Command("predict"))
async def predict_command(message: Message, command: CommandObject, db):
    if not is_person(message.from_user):
        # the outcome buttons would be pressed from the real account, so nobody could resolve it
        await message.answer(kb.texts.anonymous_sender)
        return
    text = " ".join((command.args or "").split())
    if not text:
        await message.answer(kb.texts.predict_how_to.format(stake=predictions.STAKE, max=predictions.MAX_BET))
        return
    if len(text) > predictions.TEXT_LENGTH:
        await message.answer(kb.texts.predict_too_long.format(length=predictions.TEXT_LENGTH))
        return
    prediction_id = predictions_db.create(db, message.chat.id, message.from_user.id, text)
    view = predictions.open_text(display_name(message.from_user), text, [])
    sent = await message.answer(view, reply_markup=keyboard(prediction_id))
    predictions_db.set_message(db, prediction_id, sent.message_id)


async def is_admin(bot, chat_id, user_id):
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except TelegramAPIError:
        return False
    return member.status in (ChatMemberStatus.CREATOR, ChatMemberStatus.ADMINISTRATOR)


@router.callback_query(F.data.startswith("pr "))
async def prediction_callback(callback: CallbackQuery, db):
    parsed = predictions.parse_callback(callback.data)
    current = predictions.from_row(predictions_db.get(db, parsed[0])) if parsed else None
    if not current or current.outcome:
        await callback.answer(kb.texts.predict_over)
        return
    action, user_id = parsed[1], callback.from_user.id
    if action in predictions.BET_ACTIONS:
        side = predictions.BET_ACTIONS[action]
        error = predictions.check_bet(
            db, current, user_id, side, predictions.STAKE, achievements.battle_points(db, user_id)
        )
        if error:
            await callback.answer(error, show_alert=True)
            return
        predictions_db.add_bet(db, current.id, user_id, side, predictions.STAKE)
        total = predictions_db.get_bet(db, current.id, user_id)[1]
        await callback.answer(kb.texts.bet_taken.format(total=total))
        author = prediction_names(db, [current.author])[current.author]
        view = predictions.open_text(author, current.text, predictions_db.bets(db, current.id))
        await callback.bot.edit_message_text(
            view, chat_id=current.chat_id, message_id=current.message_id, reply_markup=keyboard(current.id)
        )
        return
    # the author says how it ended; an admin can too, unless they have a bet on it
    allowed = user_id == current.author or (
        not predictions_db.get_bet(db, current.id, user_id) and await is_admin(callback.bot, current.chat_id, user_id)
    )
    if not allowed:
        await callback.answer(kb.texts.predict_not_author, show_alert=True)
        return
    users_db.register(db, callback.from_user)
    await callback.answer()
    await finish_prediction(callback.bot, db, current, predictions.OUTCOME_ACTIONS[action])
