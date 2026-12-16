from datetime import datetime, timedelta
from random import Random
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from telegram_bots.engine.db import users
from telegram_bots.engine.services import (
    achievements,
    bets,
    duel,
    fat_day,
    iq,
    loot,
    party,
    quiz,
    quotes,
    texts,
    who,
    words,
)
from telegram_bots.engine.services.people import display_name, is_visible
from telegram_bots.engine.services.reactions import Reply, StickerReplier, text_reactions
from telegram_bots.knowledge_base.fat_joke.random_phrases import random_phrase_groups
from telegram_bots.knowledge_base.fat_joke.reaction_data import (
    dick_short,
    sergios_rules,
    sternenko,
    sticker_responses,
)
from telegram_bots.knowledge_base.fat_joke.timer_data import hour_phrases
from telegram_bots.knowledge_base.fat_joke.who_data import prefix, spicy_questions, who_questions
from telegram_bots.tests.conftest import FakeRandom, make_user


def test_one_reply_per_keyword_group():
    # "сергій" and "серега" are in the same group, the old bot answered twice here
    assert text_reactions("Сергій, серега!", rng=FakeRandom()) == [Reply("text", sergios_rules[0])]


def test_text_triggers_several_kinds_of_replies():
    replies = text_reactions("який жах", rng=FakeRandom())
    assert Reply("text", "Я ж говорю, какой ужас...") in replies
    assert Reply("photo", sternenko) in replies


def test_philosophy_appears_by_chance():
    assert text_reactions("нічого цікавого", rng=FakeRandom(0.99)) == []
    assert len(text_reactions("нічого цікавого", rng=FakeRandom(0.0))) == 1


def test_random_phrase_groups_are_picked_evenly(monkeypatch):
    # a group first, then a phrase in it, so 132 Podervianskyi quotes don't drown the facts
    monkeypatch.setattr("telegram_bots.engine.services.reactions.PHILOSOPHY_CHANCE", 1)
    assert all(random_phrase_groups) and len(random_phrase_groups) == 4
    picked = {text_reactions("тишина", rng=Random(seed))[-1].value for seed in range(200)}
    assert all(picked & set(group) for group in random_phrase_groups)


def test_special_sticker_always_answered():
    replier = StickerReplier(chance=0, rng=FakeRandom())
    assert replier.reply_for(1, dick_short) == Reply("text", "Опапа! Внезапно!")


def test_ordinary_sticker_respects_chance_and_cooldown():
    now = datetime(2026, 10, 28, 12, 0)
    replier = StickerReplier(chance=0.5, cooldown=timedelta(minutes=5), rng=FakeRandom(0.1))
    assert replier.reply_for(1, "any", now=now) == Reply("text", sticker_responses[0])
    assert replier.reply_for(1, "any", now=now + timedelta(minutes=1)) is None
    assert replier.reply_for(2, "any", now=now + timedelta(minutes=1)) is not None
    assert replier.reply_for(1, "any", now=now + timedelta(minutes=6)) is not None
    assert StickerReplier(chance=0.5, rng=FakeRandom(0.9)).reply_for(1, "any", now=now) is None


@pytest.mark.parametrize(
    "iq_level, title",
    [(-5, "Пускает слюни..."), (70, "Пускает слюни..."), (71, "Обезьяна с гранатой"), (171, "Кодзима нервно курит...")],
)
def test_iq_levels(iq_level, title):
    assert iq.level_for(iq_level)[0] == title


def test_iq_table_sorted_with_prizes():
    table = iq.format_iq_table([("Low", 90), ("High", 150), ("Mid", 120), ("Last", 10)])
    assert table.index("🥇High") < table.index("🥈Mid") < table.index("🥉Low") < table.index("Last")


def test_change_message():
    assert iq.change_message(100, "Alex", increase=True)[0] == 101
    assert iq.change_message(100, "Alex", increase=False)[0] == 99


@pytest.mark.parametrize(
    "days, word",
    [(1, "день"), (2, "дня"), (4, "дня"), (5, "дней"), (11, "дней"), (14, "дней"), (21, "день"), (111, "дней")],
)
def test_days_word(days, word):
    assert texts.days_word(days) == word


def test_miss_you_message():
    assert texts.miss_you_message([]) is None
    assert "Alex @alex, о тебе мы не слышали уже 3 дня" in texts.miss_you_message([("Alex", "alex", 3)])


def test_hour_message():
    evening = datetime(2026, 11, 4, 19, 0, tzinfo=ZoneInfo("Europe/Kyiv"))
    assert texts.hour_message(evening, rng=FakeRandom()) == (
        f"Бам!!! Говорит Омниссия!\n🇺🇦 19:00 - час {hour_phrases['ua']['evening'][0]}!\n"
        f"🇩🇪 18:00 - время {hour_phrases['de']['evening'][0]}!"
    )


def test_day_part_for_hours_around_midnight():
    assert [texts.day_part(hour) for hour in (0, 5, 6, 11, 12, 17, 18, 23)] == [
        "night",
        "night",
        "morning",
        "morning",
        "day",
        "day",
        "evening",
        "evening",
    ]


def test_quote_picked_by_author_name_or_username():
    book = [("раз", "Сергій", None, "2026-10-31"), ("два", "Alex", "alex_l", "2026-03-14")]
    assert quotes.pick(book, "СЕРГ", rng=FakeRandom())[0] == "раз"
    assert quotes.pick(book, "@alex_l", rng=FakeRandom())[0] == "два"
    assert quotes.pick(book, "Вася", rng=FakeRandom()) is None
    assert quotes.format_quote(book[1], title="📜 Цитата дня") == "📜 Цитата дня\n\n«два»\n— Alex (@alex_l), 14.03.2026"


def test_fat_day_texts():
    messages = fat_day.scan_messages(("Alex", None), rng=Random(1))
    assert len(messages) == fat_day.SCAN_STEPS + 1 and "Alex" in messages[-1] and "@" not in messages[-1]
    assert fat_day.format_stats([]).startswith("Жиртрестов ещё не было")
    stats = fat_day.format_stats([("A", 3), ("B", 1), ("C", 1), ("D", 12)])
    assert stats.splitlines()[2:] == ["🥇 A — 3 раза", "🥈 B — 1 раз", "🥉 C — 1 раз", "4. D — 12 раз"]


def test_best_streak():
    assert achievements.best_streak([]) == 0
    assert achievements.best_streak([1, 1, 0, 1, 1, 1, 0]) == 3


def test_ranks():
    assert achievements.rank_for(0) == "🪖 Warrior"
    assert achievements.rank_for(50) == "🛡 Elite"
    assert achievements.rank_for(5000) == "👑 Mythical Glory"
    assert achievements.next_rank(45) == (5, "🛡 Elite")
    assert achievements.next_rank(1000) is None
    assert achievements.rank_up_line("A", 40, 49) is None
    assert achievements.rank_up_line("A", 40, 60) == "⬆️ A поднимается до ранга 🛡 Elite!"


def test_streak_and_night_achievements(db):
    users.register(db, make_user(7))
    for number, is_correct in enumerate((1, 1, 0, 1)):
        db.execute(
            "INSERT INTO Answers (telegram_id, discipline, question_number, is_correct) VALUES (7, 'geo', ?, ?)",
            (number, is_correct),
        )
    day, night = datetime(2026, 11, 1, 15), datetime(2026, 11, 1, 3)
    assert achievements.unlock_new(db, 7, day) == ["first_blood", "double_kill"]
    assert achievements.unlock_new(db, 7, day) == []
    assert achievements.unlock_new(db, 7, night) == ["night_farm"]
    assert achievements.battle_points(db, 7) == 3 * achievements.ACHIEVEMENT_BP


@pytest.mark.parametrize(
    "count, word", [(1, "сообщение"), (3, "сообщения"), (5, "сообщений"), (12, "сообщений"), (21, "сообщение")]
)
def test_plural(count, word):
    assert words.plural(count, "сообщение", "сообщения", "сообщений") == word


def test_who_result_with_a_tie_and_without_votes():
    options = [(1, "Alex", "alex"), (2, "Bob", None), (3, "Eve", None)]
    tie = who.result("Кто из нас?", options, [2, 2, 1])
    assert "это Alex и Bob! 2 голоса, делят титул поровну" in tie.as_kwargs()["text"]
    assert [entity.user.id for entity in tie.as_kwargs()["entities"]] == [1, 2]
    assert "Никто не проголосовал" in who.result("Кто из нас?", options, [0, 0, 0]).as_kwargs()["text"]


def test_who_options():
    assert who.pick_options([(1, "Alex", None)]) is None
    many = [(number, f"P{number}", None) for number in range(15)]
    assert len(who.pick_options(many, Random(1))) == who.MAX_OPTIONS
    assert who.option_labels([(1, "Alex", "a1"), (2, "Alex", None), (3, "Bob", "b")]) == ["Alex (@a1)", "Alex", "Bob"]


def test_who_questions_go_round():
    mild = {prefix + question for question in who_questions}
    spicy = {prefix + question for question in spicy_questions}
    assert len(mild) == len(who_questions) >= 100 and len(spicy) == len(spicy_questions) >= 100
    assert not mild & spicy
    every = mild | spicy
    last_ones = {prefix + who_questions[5], prefix + spicy_questions[5]}
    rng = Random(3)
    assert {who.pick_question(every - last_ones, rng) for _ in range(30)} == last_ones
    assert who.pick_question(every) in every


def test_who_questions_are_half_spicy():
    rng = Random(5)
    picked = [who.pick_question(set(), rng) for _ in range(1000)]
    share = sum(question.removeprefix(prefix) in spicy_questions for question in picked) / len(picked)
    assert 0.45 < share < 0.55


def test_duel_winner():
    question = quiz.get_question("geo", 1)
    right, wrong = min(question.correct), next(i for i in range(4) if i not in question.correct)

    def outcome(a, b):
        return duel.winner_of(duel.Duel(1, -1, 1, 7, 8, "geo", 1, "active", 0.0, *a, *b), question)

    assert outcome((right, 3.0), (right, 5.0)) == 7
    assert outcome((right, 5.0), (right, 3.0)) == 8
    assert outcome((wrong, 1.0), (right, 9.0)) == 8
    assert outcome((wrong, 1.0), (None, None)) is None
    assert outcome((right, 2.0), (right, 2.0)) is None
    assert duel.parse_callback("duel a 5 2") == ("a", 5, 2) and duel.parse_callback("duel yes 5") == ("yes", 5, None)
    assert duel.parse_callback("duel maybe 5") is None and duel.parse_callback("q geo 1 1") is None


def test_bet_payouts():
    placed = [(1, 7, 30), (2, 7, 10), (3, 8, 20)]
    assert bets.payouts(placed, 7) == {1: 45, 2: 15, 3: 0}
    assert bets.payouts(placed, 8) == {1: 0, 2: 0, 3: 60}
    assert bets.payouts(placed, None) == {1: 30, 2: 10, 3: 20}
    # nobody bet on the winner: everyone gets the stake back
    assert bets.payouts([(1, 8, 10)], 7) == {1: 10}
    assert bets.parse_callback("bet 3 7") == (3, 7) and bets.parse_callback("bet x 7") is None


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (None, (5, "")),
        ("ранкед в 21:00", (5, "ранкед в 21:00")),
        ("3", (3, "")),
        ("2  ранкед в 21:00", (2, "ранкед в 21:00")),
        # only 2, 3 and 5 are sizes, anything else stays in the comment
        ("4 ранкед", (5, "4 ранкед")),
        ("21:00", (5, "21:00")),
    ],
)
def test_party_size_from_args(args, expected):
    assert party.parse_args(args) == expected


def test_loot_comes_day_and_night_at_random_minutes():
    rng = Random(7)
    start = datetime(2026, 11, 16, tzinfo=ZoneInfo("Europe/Kyiv"))
    windows = [start + timedelta(hours=hours) for hours in range(0, 24 * 100, loot.WINDOW_HOURS)]
    planned = [(window, loot.spawn_time(window, rng)) for window in windows]
    assert all(window <= at < window + timedelta(hours=loot.WINDOW_HOURS) for window, at in planned if at)
    drops = [at for _, at in planned if at]
    # about 3 a day, half of them from 20:00 to 08:00
    assert 270 <= len(drops) <= 330
    night = sum(at.hour >= 20 or at.hour < 8 for at in drops)
    assert 0.4 < night / len(drops) < 0.6
    assert len({at.strftime("%H:%M") for at in drops}) > 200

    # started in the middle of a window: the rest of it
    now = start.replace(hour=10, minute=30)
    drops = filter(None, (loot.spawn_time(now, rng) for _ in range(50)))
    assert all(now <= at < start.replace(hour=12) for at in drops)


def test_invisible_names():
    assert not is_visible("ᅟᅟᅟ") and not is_visible("​ ") and not is_visible(None)
    assert is_visible("Ірина") and is_visible("W.")
    assert display_name(SimpleNamespace(id=5, first_name="ᅟᅟ", username="brye")) == "brye"
    assert who.option_labels([(1, "ㅤ", "ghost"), (2, "Bob", "b"), (3, "", None)]) == ["ghost", "Bob", "3"]
