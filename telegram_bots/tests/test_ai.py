"""Claude in the chat: who it answers, what it is sent, the limits and the failures. The API is a stand-in."""

import asyncio
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from aiogram import methods
from aiogram.types import Chat

from telegram_bots.config import Settings, load_settings
from telegram_bots.engine import content, main
from telegram_bots.engine.db import ai as ai_db
from telegram_bots.engine.db import chat_games as games_db
from telegram_bots.engine.scheduler import start_riddle
from telegram_bots.engine.services import chat_games
from telegram_bots.engine.services.ai import TELEGRAM_LIMIT, ChatAI, create_ai, extract_reply
from telegram_bots.tests.fake_telegram import BOT_USER, CHAT, feed, reply_update, sent_texts, text_update, user

ALEX = user(7, "Alex")
BOB = user(8, "Bob")
KEY = {"anthropic_api_key": "k", "main_chat_id": str(CHAT.id)}


class FakeClaude:
    def __init__(self):
        self.calls = []
        self.text = "ответ Claude"
        self.stop_reason = "end_turn"
        self.error = None
        self.messages = self

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        blocks = [SimpleNamespace(type="thinking", thinking="")]
        if self.text:
            blocks.append(SimpleNamespace(type="text", text=self.text))
        return SimpleNamespace(content=blocks, stop_reason=self.stop_reason)

    @property
    def prompt(self):
        return self.calls[-1]["messages"][0]["content"]


@pytest.fixture
def claude():
    return FakeClaude()


@pytest.fixture
def chat(db, bot, claude):
    """chat(from_user, text) feeds a message to a bot with Claude on, at most 2 answers for one person and 3 in all."""
    settings = Settings(bot="fat_joke", ai_daily_limit=2, ai_chat_daily_limit=3)
    dispatcher = main.build_dispatcher(db, settings, ChatAI(CHAT.id, "claude-haiku-5-5", claude))
    ids = iter(range(1, 1000))

    def say(from_user, text, reply_to=None):
        if reply_to:
            author, original_text, original_id = reply_to
            update = reply_update(from_user, text, author, original_text, next(ids), original_id)
        else:
            update = text_update(from_user, text, next(ids))
        feed(dispatcher, bot, **update)

    yield say
    for router in main.ROUTERS:
        router._parent_router = None


def test_answers_a_mention_with_the_chat_before_it(chat, bot, claude):
    chat(BOB, "кто сегодня играет?")
    assert not claude.calls
    chat(ALEX, "@Fat_Joke_Bot что скажешь?")
    assert sent_texts(bot) == ["ответ Claude"]
    assert bot.session.of_type(methods.SendMessage)[0].reply_parameters.message_id == 2
    call = claude.calls[0]
    assert call["model"] == "claude-haiku-5-5" and "/quiz" in call["system"]
    assert "<chat_history>\nBob: кто сегодня играет?\n</chat_history>" in claude.prompt
    # the message itself is not in the history too
    assert claude.prompt.count("что скажешь?") == 1


def test_remembers_its_own_answers(chat, claude):
    chat(ALEX, "@fat_joke_bot привет")
    chat(BOB, "@fat_joke_bot и мне")
    assert "Alex: @fat_joke_bot привет\nFatJoke (ты): ответ Claude" in claude.prompt


def test_no_keyword_reactions_next_to_the_answer(chat, bot):
    chat(ALEX, "@fat_joke_bot Сергій, серега, хайль")
    assert sent_texts(bot) == ["ответ Claude"] and not bot.session.of_type(methods.SendSticker)


def test_other_mentions_and_replies_are_not_for_it(chat, claude):
    chat(ALEX, "@fat_joke_bot2 привет")
    chat(ALEX, "согласен", reply_to=(BOB, "играем?", 500))
    assert not claude.calls


def test_answers_a_reply_to_the_bot(chat, claude):
    chat(ALEX, "почему?", reply_to=(BOT_USER, "Бам!!!", 500))
    assert "<replied_to>\nFatJoke (ты): Бам!!!\n</replied_to>" in claude.prompt


def test_games_keep_their_replies(chat, db, bot, claude):
    db.execute("INSERT INTO DailyQuestions (chat_id, message_id, number) VALUES (?, 500, 0)", (CHAT.id,))
    chat(ALEX, "пицца", reply_to=(BOT_USER, "Вопрос дня", 500))
    games_db.save_anon(db, BOB.id, "2026-12-11", CHAT.id, 600)
    chat(ALEX, "кто это?", reply_to=(BOT_USER, "Анонимно", 600))
    assert not claude.calls


def test_riddle_guesses_are_not_for_it(chat, db, bot, claude):
    content.activate("servo_skull")
    try:
        asyncio.run(start_riddle(bot, db, CHAT.id))
        riddle = chat_games.get_riddle(games_db.open_riddle(db, CHAT.id)[2])
        chat(ALEX, "хм, не знаю", reply_to=(BOT_USER, "підказка", 500))
        assert not claude.calls
        # /ask with the answer in it doesn't solve the riddle
        chat(ALEX, f"/ask {riddle.answers[0]}")
        assert len(claude.calls) == 1 and games_db.open_riddle(db, CHAT.id)
        assert "українською" in claude.calls[0]["system"]
        # a reply to Claude's own answer goes on with the conversation
        chat(ALEX, "а чому?", reply_to=(BOT_USER, "ответ Claude", bot.session.next_message_id))
        assert len(claude.calls) == 2
    finally:
        content.activate(content.DEFAULT_BOT)


def test_ask_command(chat, bot, claude):
    chat(ALEX, "/ask")
    assert not claude.calls and sent_texts(bot)[-1].startswith("Спрашивай")
    chat(ALEX, "/ask@fat_joke_bot почему небо синее")
    assert "Alex: почему небо синее\n</message_to_you>" in claude.prompt
    chat(ALEX, "/ask", reply_to=(BOB, "земля плоская", 500))
    assert "Bob: земля плоская" in claude.prompt and "Что скажешь об этом сообщении?" in claude.prompt


def test_limits(chat, bot, claude):
    for _ in range(3):
        chat(ALEX, "@fat_joke_bot привет")
    assert len(claude.calls) == 2 and "2 ответов в день" in sent_texts(bot)[-1]
    chat(BOB, "@fat_joke_bot привет")
    chat(BOB, "@fat_joke_bot привет")
    assert len(claude.calls) == 3 and sent_texts(bot)[-1] == content.kb.texts.ai_chat_limit


def test_failure_is_a_joke_and_costs_nothing(chat, db, bot, claude):
    claude.error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))
    chat(ALEX, "@fat_joke_bot привет")
    assert sent_texts(bot) == [content.kb.texts.ai_failed]
    claude.error, claude.text = None, ""
    chat(ALEX, "@fat_joke_bot привет")
    assert sent_texts(bot)[-1] == content.kb.texts.ai_failed
    assert db.fetch_one("SELECT SUM(count) FROM AiRequests")[0] == 0


def test_refusal(chat, db, bot, claude):
    claude.stop_reason = "refusal"
    chat(ALEX, "@fat_joke_bot привет")
    assert sent_texts(bot) == [content.kb.texts.ai_refused]
    # the API call was made, so it counts
    assert db.fetch_one("SELECT SUM(count) FROM AiRequests")[0] == 1


def test_long_answer_fits_telegram(chat, bot, claude):
    claude.text = "а" * 5000
    chat(ALEX, "@fat_joke_bot привет")
    assert len(sent_texts(bot)[0]) == TELEGRAM_LIMIT


def test_notes_to_itself_stay_out_of_the_chat(chat, bot, claude):
    claude.text = "Lars пише російською, але відповідаю українською. Тон: сарказм.\n\n<reply>Дякую, Ларсе.</reply>"
    chat(ALEX, "@fat_joke_bot привет")
    assert sent_texts(bot) == ["Дякую, Ларсе."]
    # nor are they kept in the history
    chat(ALEX, "@fat_joke_bot ещё")
    assert "Тон: сарказм" not in claude.prompt


def test_extract_reply():
    assert extract_reply("<reply>\nпервый\n\nвторой\n</reply>") == "первый\n\nвторой"
    assert extract_reply("без тегов") == "без тегов"
    assert extract_reply("<reply>оборвался") == "оборвался"
    assert extract_reply("<reply></reply>") == ""


def test_only_the_main_chat(db, bot, claude):
    ai = ChatAI(-1, "claude-haiku-5-5", claude)
    dispatcher = main.build_dispatcher(db, ai=ai)
    try:
        for text in ("@fat_joke_bot привет", "/ask привет"):
            feed(dispatcher, bot, **text_update(ALEX, text))
        private = text_update(ALEX, "/ask привет")["message"]
        private = private.model_copy(update={"chat": Chat(id=7, type="private")})
        feed(dispatcher, bot, message=private)
    finally:
        for router in main.ROUTERS:
            router._parent_router = None
    assert not claude.calls and not ai.memory.lines


def test_off_without_claude(db, bot, dispatcher):
    feed(dispatcher, bot, **text_update(ALEX, "@fat_joke_bot привет"))
    assert sent_texts(bot) == []
    feed(dispatcher, bot, **text_update(ALEX, "/ask привет"))
    assert sent_texts(bot) == [content.kb.texts.ai_off]


def test_create_ai():
    ai = create_ai(Settings(bot="fat_joke", **KEY))
    assert ai.serves(CHAT.id) and ai.model == "claude-haiku-5-5"
    assert create_ai(Settings(bot="fat_joke")) is None
    assert create_ai(Settings(bot="fat_joke", ai_enabled=False, **KEY)) is None
    assert "'k'" not in repr(Settings(bot="fat_joke", **KEY))


def test_key_from_env():
    assert load_settings("fat_joke", {"ANTHROPIC_API_KEY": "shared"}).anthropic_api_key == "shared"
    env = {"ANTHROPIC_API_KEY": "shared", "SERVO_SKULL_ANTHROPIC_API_KEY": "own"}
    assert load_settings("servo_skull", env).anthropic_api_key == "own"


def test_request_counts(db):
    ai_db.add_request(db, 1, 7, "2026-12-11")
    ai_db.add_request(db, 1, 8, "2026-12-11")
    assert ai_db.requests_by(db, 1, 7, "2026-12-11") == 1 and ai_db.requests_in(db, 1, "2026-12-11") == 2
    assert ai_db.requests_by(db, 1, 7, "2026-12-12") == 0


def test_personal_tone(chat, claude, monkeypatch):
    monkeypatch.setattr(content.kb.ai_data, "personal_tones", {"alex": "с ним тепло"})
    chat(ALEX, "@fat_joke_bot привет")
    assert "<author_tone>\nс ним тепло\n</author_tone>" in claude.prompt
    chat(BOB, "@fat_joke_bot и мне")
    assert "<author_tone>" not in claude.prompt
