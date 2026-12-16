import random

from aiogram.types import User
from aiogram.utils.formatting import Text, TextMention

from telegram_bots.engine.content import kb
from telegram_bots.engine.services.people import mention, shown_name
from telegram_bots.engine.services.words import plural

# a Telegram poll takes 2 to 10 options
MIN_OPTIONS = 2
MAX_OPTIONS = 10
POLL_HOURS = 3


def pick_question(used, rng=random):
    """A question not asked in this chat yet, half the time a spicy one; when all of a list are asked, they go round.

    Each list goes round on its own, so the spicy half stays half however long the lists are.
    """
    data = kb.who_data
    prefix, questions = data.prefix, rng.choice([pool for pool in (data.who_questions, data.spicy_questions) if pool])
    fresh = [question for question in questions if prefix + question not in used]
    return prefix + rng.choice(fresh or questions)


def pick_options(members, rng=random):
    """(telegram_id, name, username) of up to 10 members, shuffled; None if there are fewer than two."""
    if len(members) < MIN_OPTIONS:
        return None
    return rng.sample(list(members), min(len(members), MAX_OPTIONS))


def option_labels(options):
    """Names on the poll; a username tells apart people with the same name."""
    names = [shown_name(name, username, user_id) for user_id, name, username in options]
    return [
        mention(name, username) if names.count(name) > 1 else name
        for name, (_, _, username) in zip(names, options, strict=True)
    ]


def result(question, options, counts, bribed=()):
    """Announcement of who got the most votes, with a real mention of each winner.

    bribed: telegram_id of those who bought a vote for themselves in /shop, each gets one more."""
    bribers = [option for option in options if option[0] in bribed]
    counts = [count + (option[0] in bribed) for option, count in zip(options, counts, strict=False)]
    best = max(counts, default=0)
    if not best:
        return Text(kb.texts.who_no_votes.format(question=question))
    winners = [option for option, count in zip(options, counts, strict=False) if count == best]
    parts = [kb.texts.who_result.format(question=question)]
    for index, (user_id, name, username) in enumerate(winners):
        if index:
            parts.append(kb.texts.who_and)
        name = shown_name(name, username, user_id)
        parts.append(TextMention(name, user=User(id=user_id, is_bot=False, first_name=name)))
    votes = plural(best, *kb.texts.vote_forms)
    parts.append(f"! {best} {votes}" + (kb.texts.who_shared if len(winners) > 1 else " 🏆"))
    if bribers:
        names = ", ".join(shown_name(name, username, user_id) for user_id, name, username in bribers)
        parts.append(kb.texts.who_bribed.format(names=names))
    return Text(*parts)
