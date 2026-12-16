"""/predict: the chat bets BP on whether something comes true; the author says how it ended.

The money goes as in duel bets (services/bets.py): those who guessed right get their stake back and share
the losers' stakes by their own; nobody on the right side, a cancel or no answer for too long gives everyone
their stake back.
"""

from dataclasses import dataclass

from telegram_bots.engine.content import kb
from telegram_bots.engine.db import predictions as predictions_db
from telegram_bots.engine.services.bets import payouts

YES, NO = 1, 0
STAKE = 10
MAX_BET = 50
# bets are taken this long after the start, so nobody bets once the answer is plain to see
BETS_MINUTES = 120
# an open prediction nobody resolved is cancelled after this, the stakes go back
OPEN_DAYS = 7
TEXT_LENGTH = 300

# callback data: "pr <id> <action>", the action is "y"/"n" for a bet, "Y"/"N" for the outcome, "c" for a cancel
BET_ACTIONS = {"y": YES, "n": NO}
OUTCOME_ACTIONS = {"Y": "yes", "N": "no", "c": "cancelled"}


@dataclass(frozen=True)
class Prediction:
    id: int
    chat_id: int
    message_id: int
    author: int
    text: str
    created_at: str
    outcome: str | None


def from_row(row):
    return Prediction(*row) if row else None


def callback(prediction_id, action):
    return f"pr {prediction_id} {action}"


def parse_callback(data):
    """(prediction id, action) or None."""
    parts = (data or "").split(" ")
    if len(parts) == 3 and parts[0] == "pr" and parts[1].isdigit() and parts[2] in {*BET_ACTIONS, *OUTCOME_ACTIONS}:
        return int(parts[1]), parts[2]
    return None


def check_bet(db, current, user_id, side, amount, balance):
    """Why the bet can't be made, or None if it can."""
    if current.outcome:
        return kb.texts.predict_over
    if predictions_db.minutes_open(db, current.id) > BETS_MINUTES:
        return kb.texts.predict_bets_closed
    if user_id == current.author:
        return kb.texts.predict_by_author
    placed = predictions_db.get_bet(db, current.id, user_id)
    if placed and placed[0] != side:
        return kb.texts.bet_other_side
    if (placed[1] if placed else 0) + amount > MAX_BET:
        return kb.texts.predict_too_big.format(max=MAX_BET)
    if amount > balance:
        return kb.texts.bet_no_money.format(balance=balance)
    return None


def settle(db, current, outcome):
    """Pays the bets out by the outcome ("yes", "no" or "cancelled"); returns {telegram_id: payout}."""
    placed = predictions_db.bets(db, current.id)
    winner = {"yes": YES, "no": NO}.get(outcome)
    paid = payouts(placed, winner)
    predictions_db.settle(db, current.id, paid)
    return placed, paid


def bank_line(placed):
    if not placed:
        return kb.texts.predict_bank_empty.format(max=MAX_BET)
    yes = sum(amount for _, side, amount in placed if side == YES)
    no = sum(amount for _, side, amount in placed if side == NO)
    return kb.texts.predict_bank.format(yes=yes, no=no, count=len(placed))


def open_text(author_name, text, placed):
    return kb.texts.predict_open.format(
        author=author_name, text=text, hours=BETS_MINUTES // 60, days=OPEN_DAYS, bank=bank_line(placed)
    )


def result_text(author_name, text, outcome, placed, paid, names):
    """names: {telegram_id: name} of the bettors."""
    lines = [kb.texts.predict_result[outcome].format(author=author_name, text=text)]
    for user_id, _, amount in placed:
        change = paid[user_id] - amount
        lines.append(f"{names[user_id]}: {'+' if change >= 0 else '−'}{abs(change)} {kb.theme_data.points}")
    return "\n".join(lines)


def open_rows(prediction_id):
    texts = kb.texts
    return [
        [
            (texts.predict_yes_button.format(stake=STAKE), callback(prediction_id, "y")),
            (texts.predict_no_button.format(stake=STAKE), callback(prediction_id, "n")),
        ],
        [
            (texts.predict_came_true_button, callback(prediction_id, "Y")),
            (texts.predict_failed_button, callback(prediction_id, "N")),
            (texts.predict_cancel_button, callback(prediction_id, "c")),
        ],
    ]
