"""BP spent in /shop, bets of the chat with /predict and Claude's evening chronicle."""

import asyncio
import json
from datetime import datetime

import pytest
from aiogram import methods

from telegram_bots.config import Settings
from telegram_bots.engine import main
from telegram_bots.engine.db import chat_log as chat_log_db
from telegram_bots.engine.db import who_polls as who_db
from telegram_bots.engine.scheduler import KYIV, close_predictions, close_who_polls, evening_chronicle
from telegram_bots.engine.services import achievements, shop
from telegram_bots.engine.services.ai import ChatAI
from telegram_bots.tests.fake_telegram import CHAT, feed, press, reply_update, sent_texts, text_update, user
from telegram_bots.tests.test_ai import FakeClaude

ALEX = user(7, "Alex")
BOB = user(8, "Bob")
CARL = user(9, "Carl")


def give(db, user_id, points):
    db.execute(
        "INSERT INTO Loot (chat_id, message_id, kind, points, taken_by) VALUES (?, ?, 'red', ?, ?)",
        (CHAT.id, user_id * 1000 + points, points, user_id),
    )


def balance(db, user_id):
    return achievements.battle_points(db, user_id)


@pytest.fixture
def claude():
    return FakeClaude()


@pytest.fixture
def chat(db, bot, claude):
    """chat(from_user, text) feeds a message to a bot with Claude on in CHAT."""
    ai = ChatAI(CHAT.id, "claude-haiku-5-5", claude)
    dispatcher = main.build_dispatcher(db, Settings(bot="fat_joke"), ai)
    ids = iter(range(1, 1000))

    def say(from_user, text, reply_to=None):
        if reply_to:
            update = reply_update(from_user, text, reply_to[0], reply_to[1], next(ids), 900)
        else:
            update = text_update(from_user, text, next(ids))
        feed(dispatcher, bot, **update)

    say.dispatcher, say.ai = dispatcher, ai
    say.prediction_message = lambda: db.fetch_one("SELECT message_id FROM Predictions WHERE id = 1")[0]
    yield say
    for router in main.ROUTERS:
        router._parent_router = None


def test_shop_lists_prices_and_balance(chat, db, bot):
    give(db, 7, 25)
    chat(ALEX, "/shop")
    text = sent_texts(bot)[-1]
    assert "У тебя 25 BP" in text and f"{shop.PRICES[shop.ROAST]} BP" in text and "/bribe" in text


def test_title(chat, db, bot):
    chat(ALEX, "/title Повелитель Черепах")
    assert sent_texts(bot)[-1] == "Это стоит 50 BP, а у тебя 0. Иди фарми 🌾"
    give(db, 7, 60)
    chat(ALEX, "/title " + "x" * 40)
    assert sent_texts(bot)[-1].startswith("Такой титул не повесить")
    chat(ALEX, "/title Повелитель   Черепах")
    assert sent_texts(bot)[-1] == "🏷 Alex теперь «Повелитель Черепах». Купил(а) за свои, имеет право"
    assert balance(db, 7) == 10
    chat(ALEX, "/me")
    assert "🏷 Титул: Повелитель Черепах" in sent_texts(bot)[-1]


def test_shield_keeps_out_of_the_fatty(chat, db, bot, monkeypatch):
    monkeypatch.setattr("telegram_bots.engine.handlers.fat_day.SCAN_PAUSE_SECONDS", 0)
    for person in (ALEX, BOB):
        give(db, person.id, 50)
        chat(person, "привет")
    chat(ALEX, "/shield")
    assert sent_texts(bot)[-1].startswith("🛡 Alex купил(а) иммунитет")
    chat(ALEX, "/shield")
    assert sent_texts(bot)[-1] == "Щит на сегодня у тебя уже есть 🛡"
    assert balance(db, 7) == 10
    chat(BOB, "/fat")
    day = datetime.now(KYIV).date().isoformat()
    assert db.fetch_one("SELECT telegram_id FROM FatDays WHERE day = ?", (day,))[0] == 8
    chat(BOB, "/shield")
    assert sent_texts(bot)[-1] == "Жиртрест дня уже выбран, щит поздно покупать 🍩"


def test_everyone_shielded(chat, db, bot):
    give(db, 7, 50)
    chat(ALEX, "/shield")
    chat(ALEX, "/fat")
    assert sent_texts(bot)[-1].startswith("Все откупились щитами")


def test_bribe_adds_a_vote(chat, db, bot):
    chat(ALEX, "/bribe")
    assert sent_texts(bot)[-1].startswith("Сейчас нет опроса")
    give(db, 7, 20)
    chat(BOB, "привет")
    chat(ALEX, "/who")
    poll = bot.session.of_type(methods.SendPoll)[-1]
    chat(CARL, "/bribe")
    assert sent_texts(bot)[-1].startswith("Тебя нет в вариантах")
    chat(ALEX, "/bribe")
    assert sent_texts(bot)[-1].startswith("💸 Alex купил(а) себе +1 голос")
    chat(ALEX, "/bribe")
    assert sent_texts(bot)[-1].startswith("Ты уже купил(а) голос")
    assert balance(db, 7) == 5

    # one honest vote each, the bought one decides
    bot.session.poll_votes = [1, 1]
    db.execute("UPDATE WhoPolls SET created_at = datetime('now', '-4 hours')")
    asyncio.run(close_who_polls(bot, db))
    announce = sent_texts(bot)[-1]
    options = who_db.open_options(db, CHAT.id) or (None, json.loads(db.fetch_one("SELECT options FROM WhoPolls")[0]))
    alex_label = poll.options[[option[0] for option in options[1]].index(7)]
    assert f"это {alex_label}! 2 голоса 🏆" in announce and f"С купленными голосами: {alex_label}" in announce


def test_roast(chat, db, bot, claude):
    chat(BOB, "завтра точно начну бегать")
    chat(BOB, "ну или послезавтра")
    chat(ALEX, "/roast @bob")
    assert sent_texts(bot)[-1] == "Это стоит 30 BP, а у тебя 0. Иди фарми 🌾" and not claude.calls
    give(db, 7, 40)
    chat(ALEX, "/roast")
    assert sent_texts(bot)[-1].startswith("Кого жарим?")
    chat(ALEX, "/roast", reply_to=(BOB, "ну или послезавтра"))
    assert sent_texts(bot)[-1] == "ответ Claude"
    assert "<their_messages>\nзавтра точно начну бегать\nну или послезавтра\n</their_messages>" in claude.prompt
    assert "Alex заплатил(а) тебе, чтобы ты прожарил(а) Bob" in claude.prompt
    assert "<target_tone>\n" not in claude.prompt
    assert balance(db, 7) == 10


def test_roast_of_someone_quiet_or_gentle(chat, db, bot, claude, monkeypatch):
    give(db, 7, 100)
    chat(CARL, "/me")
    chat(ALEX, "/roast @carl")
    assert sent_texts(bot)[-1].startswith("Я ещё не набрал на Carl компромата") and not claude.calls
    monkeypatch.setattr("telegram_bots.knowledge_base.fat_joke.ai_data.personal_tones", {"carl": "с ним по-доброму"})
    chat(CARL, "я тут")
    chat(ALEX, "/roast @carl")
    assert "<target_tone>\nс ним по-доброму\n</target_tone>" in claude.prompt
    assert balance(db, 7) == 70


def test_failed_roast_costs_nothing(chat, db, bot, claude):
    give(db, 7, 40)
    chat(BOB, "привет")
    claude.text = ""
    chat(ALEX, "/roast @bob")
    assert sent_texts(bot)[-1] == "Мозг завис, перезагружаю. Попробуй чуть позже 🫠"
    assert balance(db, 7) == 40


def prediction_press(chat, bot, from_user, action):
    feed(chat.dispatcher, bot, **press(from_user, chat.prediction_message(), f"pr 1 {action}"))


def toasts(bot):
    return [request.text for request in bot.session.of_type(methods.AnswerCallbackQuery)]


def test_prediction_comes_true(chat, db, bot):
    chat(ALEX, "/predict")
    assert sent_texts(bot)[-1].startswith("Пари на что угодно")
    for person, points in ((BOB, 30), (CARL, 10), (ALEX, 10)):
        give(db, person.id, points)
    chat(ALEX, "/predict Lars опять опоздает")
    assert sent_texts(bot)[-1].startswith("🔮 Пари от Alex:\n«Lars опять опоздает»")
    prediction_press(chat, bot, ALEX, "y")
    assert toasts(bot)[-1].startswith("Ставить на своё же пари нельзя")
    prediction_press(chat, bot, BOB, "y")
    prediction_press(chat, bot, BOB, "y")
    prediction_press(chat, bot, CARL, "n")
    prediction_press(chat, bot, CARL, "y")
    assert toasts(bot)[-1].startswith("Ты уже поставил(а) на другого")
    shown = bot.session.of_type(methods.EditMessageText)[-1].text
    assert "Сбудется: 20 BP, не сбудется: 10 BP (ставок: 2)" in shown
    assert (balance(db, 8), balance(db, 9)) == (10, 0)

    prediction_press(chat, bot, CARL, "Y")
    assert toasts(bot)[-1] == "Исход отмечает автор пари 🤚"
    prediction_press(chat, bot, ALEX, "Y")
    result = bot.session.of_type(methods.EditMessageText)[-1].text
    assert result.startswith("🔮 «Lars опять опоздает»\n\n✅ Сбылось!")
    assert "Bob: +10 BP" in result and "Carl: −10 BP" in result
    assert (balance(db, 8), balance(db, 9)) == (40, 0)
    prediction_press(chat, bot, BOB, "y")
    assert toasts(bot)[-1] == "Это пари уже закончилось"


def test_prediction_bets_close_and_expire(chat, db, bot):
    give(db, 8, 50)
    chat(ALEX, "/predict дождь")
    prediction_press(chat, bot, BOB, "n")
    db.execute("UPDATE Predictions SET created_at = datetime('now', '-3 hours')")
    prediction_press(chat, bot, BOB, "n")
    assert toasts(bot)[-1].startswith("Ставки на это пари уже не принимаются")
    assert balance(db, 8) == 40
    asyncio.run(close_predictions(bot, db))
    assert balance(db, 8) == 40
    db.execute("UPDATE Predictions SET created_at = datetime('now', '-8 days')")
    asyncio.run(close_predictions(bot, db))
    assert "так и не сказал(а)" in bot.session.of_type(methods.EditMessageText)[-1].text
    assert balance(db, 8) == 50


def test_admin_can_cancel_a_prediction(chat, db, bot):
    give(db, 8, 50)
    chat(ALEX, "/predict дождь")
    prediction_press(chat, bot, BOB, "y")
    bot.session.admins.add(8)
    # an admin with a bet on it can't
    prediction_press(chat, bot, BOB, "c")
    assert toasts(bot)[-1] == "Исход отмечает автор пари 🤚"
    bot.session.admins.add(9)
    prediction_press(chat, bot, CARL, "c")
    assert "Пари отменено" in bot.session.of_type(methods.EditMessageText)[-1].text
    assert balance(db, 8) == 50


def test_chat_log_keeps_the_group_messages(chat, db):
    chat(ALEX, "привет всем")
    chat(ALEX, "/me")
    assert chat_log_db.by_user(db, CHAT.id, 7, 10) == ["привет всем"]
    db.execute("UPDATE ChatLog SET sent_at = datetime('now', '-4 days')")
    chat_log_db.forget_old(db)
    assert chat_log_db.by_user(db, CHAT.id, 7, 10) == []


def test_evening_chronicle(chat, db, bot, claude, monkeypatch):
    monkeypatch.setattr("telegram_bots.knowledge_base.fat_joke.ai_data.personal_tones", {"bob": "с ним тепло"})
    chat(ALEX, "одно сообщение")
    asyncio.run(evening_chronicle(bot, db, CHAT.id, chat.ai))
    # a quiet day: nothing to write about
    assert not claude.calls
    for number in range(20):
        chat(BOB if number % 2 else ALEX, f"сообщение {number}")
    claude.text = "<reply>📜 Летопись дня</reply>"
    asyncio.run(evening_chronicle(bot, db, CHAT.id, chat.ai))
    assert sent_texts(bot)[-1] == "📜 Летопись дня"
    assert "Bob: сообщение 19" in claude.prompt and "«Летопись дня»" in claude.prompt
    assert "<people_tones>\nBob: с ним тепло\n</people_tones>" in claude.prompt
    assert chat.ai.memory.is_answer(CHAT.id, bot.session.next_message_id)
