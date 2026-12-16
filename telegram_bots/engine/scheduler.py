import functools
import logging
import random
import time
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.types import LinkPreviewOptions, ReplyParameters
from aiogram.utils.keyboard import InlineKeyboardBuilder
from anthropic import AnthropicError
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from telegram_bots.config import env_prefix
from telegram_bots.engine import content
from telegram_bots.engine.content import kb
from telegram_bots.engine.db import bets as bets_db
from telegram_bots.engine.db import chat_games as games_db
from telegram_bots.engine.db import chat_log as chat_log_db
from telegram_bots.engine.db import duels as duels_db
from telegram_bots.engine.db import loot as loot_db
from telegram_bots.engine.db import news as news_db
from telegram_bots.engine.db import predictions as predictions_db
from telegram_bots.engine.db import quiz as quiz_db
from telegram_bots.engine.db import quotes as quotes_db
from telegram_bots.engine.db import shop as shop_db
from telegram_bots.engine.db import users as users_db
from telegram_bots.engine.db import who_polls as who_db
from telegram_bots.engine.db.backup import backup_database
from telegram_bots.engine.services import (
    bets,
    birthdays,
    chat_games,
    duel,
    loot,
    monthly,
    news,
    predictions,
    quiz,
    quotes,
    shop,
    texts,
    weekly,
    who,
)
from telegram_bots.engine.services.ai import (
    CHRONICLE_LINES,
    CHRONICLE_MIN_LINES,
    EmptyAnswer,
    Refused,
    chronicle_prompt,
    personal_tone,
)
from telegram_bots.engine.services.members import present_members
from telegram_bots.engine.services.people import mention
from telegram_bots.engine.services.quiet_hours import is_quiet

logger = logging.getLogger(__name__)
KYIV = ZoneInfo("Europe/Kyiv")


def not_in_chat_hint():
    return (
        f"is the bot a member of this chat? Check {env_prefix(content.active())}_MAIN_CHAT_ID, "
        "/chat_id shows the id of any chat"
    )


def chat_job(job):
    """Turns Telegram errors of a scheduled chat message into one readable log line instead of a traceback."""

    @functools.wraps(job)
    async def wrapper(*args, **kwargs):
        try:
            return await job(*args, **kwargs)
        except TelegramAPIError as error:
            logger.error(
                "%s: can't send to chat %s: %s (%s)",
                job.__name__,
                kwargs.get("chat_id"),
                error.message,
                not_in_chat_hint(),
            )

    return wrapper


async def check_chat(bot, chat_id):
    """Logs an error at start if the bot can't write to the main chat."""
    try:
        member = await bot.get_chat_member(chat_id, bot.id)
    except TelegramAPIError as error:
        logger.error("main chat %s: %s (%s)", chat_id, error.message, not_in_chat_hint())
        return False
    if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
        status = "been kicked from" if member.status == ChatMemberStatus.KICKED else "left"
        logger.error("main chat %s: the bot has %s it (%s)", chat_id, status, not_in_chat_hint())
        return False
    return True


@chat_job
async def hourly_bam(bot, db, chat_id):
    """The time message."""
    await bot.send_message(chat_id, texts.hour_message(datetime.now(KYIV)))


def plan_loot(scheduler, bot, db, chat_id, rng=random):
    """Maybe puts a loot drop at a random moment of the current window, see loot.WINDOW_HOURS."""
    at = loot.spawn_time(datetime.now(KYIV), rng)
    if at:
        scheduler.add_job(loot_drop, "date", run_date=at, kwargs={"bot": bot, "db": db, "chat_id": chat_id})


@chat_job
async def loot_drop(bot, db, chat_id, rng=random):
    """An MLBB objective for the fastest to take."""
    kind = loot.roll(rng)
    keyboard = InlineKeyboardBuilder()
    keyboard.button(text=kb.theme_data.loot_button, callback_data=loot.CALLBACK)
    sent = await bot.send_message(chat_id, loot.spawn_text(kind), reply_markup=keyboard.as_markup())
    loot_db.create(db, int(chat_id), sent.message_id, kind.code, kind.points)


def build_keyboard(rendered):
    keyboard = InlineKeyboardBuilder()
    for row in rendered.rows:
        for label, data in row:
            keyboard.button(text=label, callback_data=data)
    keyboard.adjust(*(len(row) for row in rendered.rows))
    return keyboard.as_markup()


async def ask_question(bot, db, chat_id, discipline=None, into_message_id=None, asked_by=None, rng=random):
    """Sends a quiz question, of the current discipline unless another one is given.

    into_message_id turns an existing message (the topic picker) into the question instead of sending a new one.
    asked_by is who called it, only they can answer; scheduled questions are for everyone.
    When a season runs out of questions, the winners are announced first.
    """
    discipline = discipline or quiz.current_discipline(db)
    picked = quiz.pick_question(db, discipline, rng)
    if picked.finished_season:
        await bot.send_message(chat_id, quiz.format_season_end(discipline, picked.finished_season, picked.winners))

    rendered = quiz.render_question(picked.question, rng)
    keyboard, photo = build_keyboard(rendered), picked.question.photo
    if into_message_id and not photo:
        await bot.edit_message_text(rendered.text, chat_id=chat_id, message_id=into_message_id, reply_markup=keyboard)
        message_id = into_message_id
    else:
        if into_message_id:
            # a text message can't turn into a photo: the topic picker goes, the question comes as a new message
            try:
                await bot.delete_message(chat_id, into_message_id)
            except TelegramAPIError as error:
                logger.warning("can't delete the topic picker %s in chat %s: %s", into_message_id, chat_id, error)
        if photo:
            sent = await bot.send_photo(chat_id, photo, caption=rendered.text, reply_markup=keyboard)
        else:
            sent = await bot.send_message(chat_id, rendered.text, reply_markup=keyboard)
        message_id = sent.message_id
    quiz_db.save_quiz_message(db, chat_id, message_id, discipline, picked.season, picked.question.number, asked_by)


@chat_job
async def scheduled_question(bot, db, chat_id, quiet_hours=None):
    if is_quiet(datetime.now(KYIV).hour, quiet_hours):
        return
    discipline = quiz.current_discipline(db)
    if quiz_db.get_open_question(db, chat_id, discipline):
        # the previous question of this discipline is still open, don't pile them up
        return
    await ask_question(bot, db, chat_id, discipline)


async def close_expired_questions(bot, db, minutes):
    for chat_id, message_id, discipline, number in quiz_db.close_expired(db, minutes):
        question = quiz.get_question(discipline, number)
        if not question:
            continue
        try:
            if question.photo:
                await bot.edit_message_caption(
                    chat_id=chat_id, message_id=message_id, caption=quiz.expired_text(question)
                )
            else:
                await bot.edit_message_text(quiz.expired_text(question), chat_id=chat_id, message_id=message_id)
        except TelegramAPIError as error:
            logger.warning("can't close expired question %s in chat %s: %s", message_id, chat_id, error)


async def update_activity(db):
    users_db.update_activity_deltas(db)


@chat_job
async def we_miss_you(bot, db, chat_id):
    message = texts.miss_you_message(users_db.get_inactive(db))
    if message:
        await bot.send_message(chat_id, message)
        if kb.reaction_data.wanted:
            await bot.send_sticker(chat_id, kb.reaction_data.wanted)


@chat_job
async def quote_of_the_day(bot, db, chat_id):
    quote = quotes_db.take_least_shown(db, int(chat_id))
    if quote:
        await bot.send_message(chat_id, quotes.format_quote(quote, title=kb.texts.quote_of_the_day))


@chat_job
async def birthday_greetings(bot, db, chat_id):
    today = datetime.now(KYIV).date()
    people = birthdays.todays(users_db.get_birthdays(db), today)
    if people:
        await bot.send_message(chat_id, **birthdays.greeting(people, today).as_kwargs())


async def post_news(bot, db, chat_id):
    """Sends the fresh news not posted to this chat yet; returns how many, 0 when there were none."""
    data = kb.news_data
    sent = news_db.sent_links(db, int(chat_id))
    items = await news.fetch_all(data.feeds)
    picked = news.pick(items, sent, datetime.now(KYIV), data.per_section, data.skip_words)
    links = [item.link for section in picked.values() for item in section]
    if not links:
        return 0
    await bot.send_message(
        chat_id,
        **news.digest(picked, data.sections, datetime.now(KYIV).date()).as_kwargs(),
        # one big preview of the first link would push the list off the screen
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
    news_db.mark_sent(db, int(chat_id), links)
    return len(links)


@chat_job
async def daily_news(bot, db, chat_id):
    await post_news(bot, db, chat_id)


@chat_job
async def weekly_summary(bot, db, chat_id):
    week = weekly.collect(db, int(chat_id), datetime.now(KYIV).date())
    await bot.send_message(chat_id, weekly.format_week(week))


@chat_job
async def monthly_summary(bot, db, chat_id):
    month = monthly.previous_month(monthly.today_in_kyiv())
    rows = monthly.standings(db, month, excluded=await monthly.admin_ids(bot, chat_id))
    await bot.send_message(chat_id, monthly.format_summary(month, rows))


async def start_who_poll(bot, db, chat_id, rng=random):
    """Sends a "Кто из нас…" poll with the chat members; returns its message_id, None with fewer than two people."""
    options = who.pick_options(await present_members(bot, db, chat_id), rng)
    if not options:
        return None
    question = who.pick_question(who_db.used_questions(db, int(chat_id)), rng)
    sent = await bot.send_poll(chat_id, question, options=who.option_labels(options), is_anonymous=False)
    who_db.create(db, int(chat_id), sent.message_id, question, options)
    return sent.message_id


@chat_job
async def who_poll(bot, db, chat_id):
    if not who_db.get_open(db, int(chat_id)):
        await start_who_poll(bot, db, chat_id)


async def close_who_polls(bot, db, hours=who.POLL_HOURS):
    for chat_id, message_id, question, options in who_db.take_expired(db, hours):
        try:
            poll = await bot.stop_poll(chat_id, message_id)
            bribed = shop_db.buyers(db, chat_id, shop.BRIBE, detail=str(message_id))
            text = who.result(question, options, [option.voter_count for option in poll.options], bribed)
            await bot.send_message(
                chat_id,
                **text.as_kwargs(),
                reply_parameters=ReplyParameters(message_id=message_id, allow_sending_without_reply=True),
            )
        except TelegramAPIError as error:
            logger.warning("can't close the who poll %s in chat %s: %s", message_id, chat_id, error.message)


async def start_this_or_that(bot, db, chat_id, rng=random):
    """Sends an anonymous "Це чи те" poll; returns its message_id, None when the bot has no such polls."""
    items = kb.chat_games_data.this_or_that
    if not items:
        return None
    number = chat_games.pick_fresh(len(items), games_db.used_this_or_that(db, int(chat_id)), rng)
    question, first, second = items[number]
    sent = await bot.send_poll(chat_id, question, options=[first, second], is_anonymous=True)
    games_db.save_this_or_that(db, int(chat_id), sent.message_id, number)
    return sent.message_id


@chat_job
async def this_or_that_poll(bot, db, chat_id):
    await start_this_or_that(bot, db, chat_id)


async def start_tonight_poll(bot, db, chat_id):
    """Sends the "Сьогодні граю в…" poll, open votes with several answers; None when the bot has none."""
    data = kb.chat_games_data
    if not data.tonight_options:
        return None
    sent = await bot.send_poll(
        chat_id, data.tonight_question, options=data.tonight_options, is_anonymous=False, allows_multiple_answers=True
    )
    return sent.message_id


@chat_job
async def tonight_poll(bot, db, chat_id):
    await start_tonight_poll(bot, db, chat_id)


@chat_job
async def daily_question(bot, db, chat_id, rng=random):
    """The question of the day: whoever answers it with a reply gets a few XP."""
    items = kb.chat_games_data.daily_questions
    if not items:
        return
    number = chat_games.pick_fresh(len(items), games_db.used_daily_questions(db, int(chat_id)), rng)
    sent = await bot.send_message(chat_id, chat_games.daily_question_text(number))
    games_db.save_daily_question(db, int(chat_id), sent.message_id, number)


async def start_riddle(bot, db, chat_id, rng=random):
    """Posts a "Вгадай гру" riddle; returns its message_id, None when the bot has no riddles."""
    items = chat_games.riddles()
    if not items:
        return None
    number = chat_games.pick_fresh(len(items), games_db.used_riddles(db, int(chat_id)), rng)
    sent = await bot.send_message(chat_id, chat_games.riddle_text(items[number]))
    games_db.create_riddle(db, int(chat_id), sent.message_id, number)
    return sent.message_id


@chat_job
async def scheduled_riddle(bot, db, chat_id):
    if not games_db.open_riddle(db, int(chat_id)):
        await start_riddle(bot, db, chat_id)


async def riddle_tick(bot, db, now=None):
    """Gives the next hint of every open riddle when it's due, and the answer when nobody got it."""
    now = time.time() if now is None else now
    for riddle_id, chat_id, message_id, number, started_at, hints_shown in games_db.all_open_riddles(db):
        riddle = chat_games.get_riddle(number)
        reply = ReplyParameters(message_id=message_id, allow_sending_without_reply=True)
        try:
            if not riddle:
                games_db.close_riddle(db, riddle_id)
            elif chat_games.is_over(riddle, started_at, now):
                if games_db.close_riddle(db, riddle_id):
                    text = kb.texts.riddle_revealed.format(answer=riddle.answers[0])
                    await bot.send_message(chat_id, text, reply_parameters=reply)
            elif chat_games.hints_due(riddle, started_at, now) > hints_shown:
                games_db.set_hints_shown(db, riddle_id, hints_shown + 1)
                await bot.send_message(chat_id, chat_games.hint_text(riddle, hints_shown + 1), reply_parameters=reply)
        except TelegramAPIError as error:
            logger.warning("can't move the riddle %s on in chat %s: %s", riddle_id, chat_id, error.message)


def duelist_names(db, current):
    names = {}
    for user_id in (current.challenger, current.opponent):
        profile = users_db.get_profile(db, user_id)
        names[user_id] = mention(profile[1], profile[2]) if profile else str(user_id)
    return names


def settle_bets(db, current, winner):
    """Pays the bets out (or back) and returns the lines about them for the duel message."""
    placed = bets_db.for_duel(db, current.id)
    paid = bets.payouts(placed, winner)
    bets_db.settle(db, current.id, paid)
    names = {}
    for user_id, _, _ in placed:
        profile = users_db.get_profile(db, user_id)
        names[user_id] = profile[1] if profile else str(user_id)
    return bets.settle_lines(placed, paid, names)


async def finish_duel(bot, db, current):
    """Picks the winner once both have answered or the time is up, and shows the result on the duel message."""
    question = quiz.get_question(current.discipline, current.question_number)
    winner = duel.winner_of(current, question) if question else None
    if not duels_db.finish(db, current.id, winner, duel.PRIZE if winner else 0):
        return
    bet_lines = settle_bets(db, current, winner)
    if not question:
        return
    text = "\n".join([duel.result_text(current, question, duelist_names(db, current), winner), *bet_lines])
    try:
        await bot.edit_message_text(text, chat_id=current.chat_id, message_id=current.message_id)
    except TelegramAPIError as error:
        logger.warning("can't show the duel %s result: %s", current.id, error.message)


async def close_duels(bot, db):
    pending, active = duels_db.stale(db, duel.ACCEPT_MINUTES, time.time() - duel.ANSWER_SECONDS)
    for row in pending:
        current = duel.from_row(row)
        if duels_db.set_status(db, current.id, "pending", "expired") and current.message_id:
            names = duelist_names(db, current)
            refunded = kb.texts.bets_refunded if settle_bets(db, current, None) else ""
            try:
                await bot.edit_message_text(
                    kb.texts.duel_expired.format(opponent=names[current.opponent], challenger=names[current.challenger])
                    + refunded,
                    chat_id=current.chat_id,
                    message_id=current.message_id,
                )
            except TelegramAPIError as error:
                logger.warning("can't close the duel %s: %s", current.id, error.message)
    for row in active:
        await finish_duel(bot, db, duel.from_row(row))


def utc_text(moment):
    """A datetime as SQLite's CURRENT_TIMESTAMP writes it, in UTC."""
    return moment.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")


def chronicle_lines(rows):
    """(Kyiv "HH:MM", name, text) of the ChatLog rows, the latest ones when there are too many."""
    lines = []
    for sent_at, name, _, text in rows[-CHRONICLE_LINES:]:
        moment = datetime.strptime(sent_at, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC).astimezone(KYIV)
        lines.append((f"{moment:%H:%M}", name, text))
    return lines


async def evening_chronicle(bot, db, chat_id, ai):
    """Claude's sarcastic chronicle of the day in the chat; nothing on a quiet day or when Claude fails."""
    now = datetime.now(KYIV)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    rows = chat_log_db.since(db, int(chat_id), utc_text(midnight))
    if len(rows) < CHRONICLE_MIN_LINES:
        return
    tones = {name: personal_tone(username) for _, name, username, _ in rows if personal_tone(username)}
    try:
        text = await ai.answer(chronicle_prompt(chronicle_lines(rows), tones, now))
    except (AnthropicError, EmptyAnswer, Refused) as error:
        logger.error("no chronicle from Claude: %s: %s", type(error).__name__, error)
        return
    try:
        sent = await bot.send_message(chat_id, text)
    except TelegramAPIError as error:
        logger.error("can't send the chronicle to chat %s: %s", chat_id, error.message)
        return
    # a reply to the chronicle goes to Claude like a reply to any of its answers
    ai.memory.add_answer(int(chat_id), sent.message_id, text)


async def forget_old_messages(db):
    chat_log_db.forget_old(db)


def prediction_names(db, user_ids):
    names = {}
    for user_id in user_ids:
        profile = users_db.get_profile(db, user_id)
        names[user_id] = profile[1] if profile else str(user_id)
    return names


async def finish_prediction(bot, db, current, outcome):
    """Settles the bets of a /predict by the outcome ("yes", "no", "cancelled" or "expired") and shows the result."""
    if not predictions_db.resolve(db, current.id, outcome):
        return
    placed, paid = predictions.settle(db, current, outcome)
    names = prediction_names(db, [current.author, *(user_id for user_id, _, _ in placed)])
    text = predictions.result_text(names[current.author], current.text, outcome, placed, paid, names)
    try:
        await bot.edit_message_text(text, chat_id=current.chat_id, message_id=current.message_id)
    except TelegramAPIError as error:
        logger.warning("can't show the prediction %s result: %s", current.id, error.message)


async def close_predictions(bot, db):
    for prediction_id in predictions_db.stale(db, predictions.OPEN_DAYS):
        await finish_prediction(bot, db, predictions.from_row(predictions_db.get(db, prediction_id)), "expired")


async def backup(db_path, backup_dir):
    backup_database(db_path, backup_dir)


def create_scheduler(
    bot,
    db,
    chat_id,
    miss_you_enabled=False,
    db_path=None,
    backup_dir=None,
    answer_minutes=15,
    quiz_schedule_enabled=False,
    quiet_hours=None,
    quote_of_the_day_enabled=False,
    weekly_summary_enabled=False,
    monthly_summary_enabled=False,
    who_poll_enabled=False,
    birthdays_enabled=False,
    news_enabled=False,
    daily_question_enabled=False,
    this_or_that_enabled=False,
    riddles_enabled=False,
    tonight_poll_enabled=False,
    chronicle_enabled=False,
    ai=None,
):
    """ai is Claude (ChatAI), None when it is off."""
    scheduler = AsyncIOScheduler(timezone=KYIV)
    scheduler.add_job(update_activity, "cron", hour=14, minute=55, kwargs={"db": db})
    scheduler.add_job(
        close_expired_questions, "interval", minutes=1, kwargs={"bot": bot, "db": db, "minutes": answer_minutes}
    )
    scheduler.add_job(close_who_polls, "interval", minutes=1, kwargs={"bot": bot, "db": db})
    scheduler.add_job(close_duels, "interval", minutes=1, kwargs={"bot": bot, "db": db})
    scheduler.add_job(riddle_tick, "interval", minutes=1, kwargs={"bot": bot, "db": db})
    scheduler.add_job(close_predictions, "interval", minutes=30, kwargs={"bot": bot, "db": db})
    scheduler.add_job(forget_old_messages, "cron", hour=4, minute=30, kwargs={"db": db})
    if db_path and backup_dir:
        # the bot may be down at 04:00 (laptop asleep, restart), so a missed backup still runs later the same day
        scheduler.add_job(
            backup,
            "cron",
            hour=4,
            minute=0,
            misfire_grace_time=20 * 60 * 60,
            coalesce=True,
            kwargs={"db_path": db_path, "backup_dir": backup_dir},
        )
    if not chat_id:
        logger.warning("%s_MAIN_CHAT_ID is not set, chat messages on a schedule are off", env_prefix(content.active()))
        return scheduler

    # every 3 hours Kyiv time: 00:00, 03:00, ..., 21:00
    scheduler.add_job(
        hourly_bam,
        "cron",
        hour="*/3",
        minute=0,
        kwargs={"bot": bot, "db": db, "chat_id": chat_id},
    )
    # loot at random moments day and night, planned at the start of each window and for the rest of it at start
    scheduler.add_job(
        plan_loot,
        "cron",
        hour=f"*/{loot.WINDOW_HOURS}",
        minute=0,
        next_run_time=datetime.now(KYIV),
        kwargs={"scheduler": scheduler, "bot": bot, "db": db, "chat_id": chat_id},
    )
    if quiz_schedule_enabled:
        scheduler.add_job(
            scheduled_question,
            "interval",
            minutes=20,
            kwargs={"bot": bot, "db": db, "chat_id": chat_id, "quiet_hours": quiet_hours},
        )
    if quote_of_the_day_enabled:
        scheduler.add_job(
            quote_of_the_day, "cron", hour=19, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id}
        )
    if who_poll_enabled:
        scheduler.add_job(who_poll, "cron", hour=12, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id})
    if birthdays_enabled:
        # a restart around 09:00 must not lose the greeting, the job still runs within the next 3 hours
        scheduler.add_job(
            birthday_greetings,
            "cron",
            hour=9,
            minute=0,
            misfire_grace_time=3 * 60 * 60,
            coalesce=True,
            kwargs={"bot": bot, "db": db, "chat_id": chat_id},
        )
    if news_enabled and kb.news_data.feeds:
        scheduler.add_job(
            daily_news,
            "cron",
            hour=10,
            minute=0,
            misfire_grace_time=3 * 60 * 60,
            coalesce=True,
            kwargs={"bot": bot, "db": db, "chat_id": chat_id},
        )
    # the chat games run only for a bot with their content in chat_games_data.py
    games = kb.chat_games_data
    if daily_question_enabled and games.daily_questions:
        scheduler.add_job(daily_question, "cron", hour=14, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id})
    if this_or_that_enabled and games.this_or_that:
        scheduler.add_job(
            this_or_that_poll, "cron", hour=16, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id}
        )
    if riddles_enabled and games.riddles:
        scheduler.add_job(
            scheduled_riddle, "cron", hour=17, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id}
        )
    if tonight_poll_enabled and games.tonight_options:
        scheduler.add_job(tonight_poll, "cron", hour=18, minute=30, kwargs={"bot": bot, "db": db, "chat_id": chat_id})
    if weekly_summary_enabled:
        scheduler.add_job(
            weekly_summary,
            "cron",
            day_of_week="sun",
            hour=20,
            minute=0,
            kwargs={"bot": bot, "db": db, "chat_id": chat_id},
        )
    if monthly_summary_enabled:
        # the top 3 of the past month for the giveaway; a restart around noon must not lose it
        scheduler.add_job(
            monthly_summary,
            "cron",
            day=1,
            hour=12,
            minute=0,
            misfire_grace_time=6 * 60 * 60,
            coalesce=True,
            kwargs={"bot": bot, "db": db, "chat_id": chat_id},
        )
    if chronicle_enabled and ai and ai.serves(int(chat_id)):
        scheduler.add_job(
            evening_chronicle, "cron", hour=22, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id, "ai": ai}
        )
    if miss_you_enabled:
        scheduler.add_job(we_miss_you, "cron", hour=15, minute=0, kwargs={"bot": bot, "db": db, "chat_id": chat_id})
    return scheduler
