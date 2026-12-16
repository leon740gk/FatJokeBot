"""Talking to Claude: the last messages of the chat, the prompt and the API call."""

import re
from collections import defaultdict, deque
from dataclasses import dataclass

from anthropic import AsyncAnthropic

from telegram_bots.engine.content import kb

# messages of the chat Claude sees besides the one it answers; kept in memory only, gone after a restart
HISTORY_SIZE = 15
HISTORY_TEXT_LENGTH = 500
QUESTION_LENGTH = 3000
# the chronicle reads a whole day, so each message is cut shorter and the latest ones are taken
CHRONICLE_TEXT_LENGTH = 300
CHRONICLE_LINES = 400
# fewer messages than this in a day and there is nothing to write about
CHRONICLE_MIN_LINES = 15
# Claude's thinking counts too, so it is well above the length of an answer
MAX_TOKENS = 4000
TIMEOUT = 45  # seconds
TELEGRAM_LIMIT = 4096
# the model now and then thinks aloud ("the tone: sarcasm, in Ukrainian") before the answer itself,
# so it marks the answer and only that goes to the chat
REPLY_FORMAT = (
    "Output format: put the message for the chat inside <reply></reply>, and nothing outside of it. "
    "Everything inside is posted to the chat word for word, so no notes about the language, the tone or the rules."
)


class Refused(Exception):
    """Claude's safety filters declined to answer."""


class EmptyAnswer(Exception):
    """There is no text in Claude's answer."""


@dataclass(frozen=True)
class Line:
    message_id: int
    author: str
    text: str


def shorten(text, limit):
    return text if len(text) <= limit else text[: limit - 1] + "…"


def extract_reply(text):
    """What is inside <reply>; the whole text when the model forgot the tags."""
    # the closing tag is missing when the answer was cut off
    match = re.search(r"<reply>(.*?)(?:</reply>|$)", text, re.DOTALL)
    return (match[1] if match else text.replace("</reply>", "")).strip()


class ChatMemory:
    def __init__(self, size=HISTORY_SIZE):
        # one more than shown: the message being answered is in here too
        self.lines = defaultdict(lambda: deque(maxlen=size + 1))
        self.answers = defaultdict(lambda: deque(maxlen=200))  # ids of the bot's own answers

    def add(self, chat_id, message_id, author, text):
        self.lines[chat_id].append(Line(message_id, author, shorten(text, HISTORY_TEXT_LENGTH)))

    def add_answer(self, chat_id, message_id, text):
        self.add(chat_id, message_id, kb.ai_data.own_name, text)
        self.answers[chat_id].append(message_id)

    def is_answer(self, chat_id, message_id):
        return message_id in self.answers[chat_id]

    def before(self, chat_id, message_id):
        return [line for line in self.lines[chat_id] if line.message_id != message_id][-HISTORY_SIZE:]


def system_prompt():
    commands = kb.reaction_data.commands_responses["help"].strip()
    return f"{kb.ai_data.system_prompt.strip()}\n\n<commands>\n{commands}\n</commands>\n\n{REPLY_FORMAT}"


def personal_tone(username):
    """How to talk to this person instead of the usual tone, or None; keyed by @username, case ignored."""
    tones = getattr(kb.ai_data, "personal_tones", {})
    return tones.get(username.lower()) if username else None


def user_prompt(history, author, question, now, replied=None, tone=None):
    """replied is (author, text) of the message the question replies to; tone is the author's personal tone."""
    parts = [f"<now>{now:%Y-%m-%d %H:%M}, Kyiv</now>"]
    if history:
        lines = "\n".join(f"{line.author}: {line.text}" for line in history)
        parts.append(f"<chat_history>\n{lines}\n</chat_history>")
    if replied:
        parts.append(f"<replied_to>\n{replied[0]}: {shorten(replied[1], QUESTION_LENGTH)}\n</replied_to>")
    if tone:
        parts.append(f"<author_tone>\n{tone.strip()}\n</author_tone>")
    parts.append(f"<message_to_you>\n{author}: {shorten(question, QUESTION_LENGTH)}\n</message_to_you>")
    return "\n\n".join(parts)


def roast_prompt(buyer, target, messages, now, tone=None):
    """Claude roasts `target` for `buyer`, who paid for it in /shop; messages are the target's own, oldest first."""
    task = kb.ai_data.roast_task.format(buyer=buyer, target=target)
    parts = [f"<now>{now:%Y-%m-%d %H:%M}, Kyiv</now>", f"<task>\n{task.strip()}\n</task>"]
    if tone:
        parts.append(f"<target_tone>\n{tone.strip()}\n</target_tone>")
    lines = "\n".join(shorten(text, HISTORY_TEXT_LENGTH) for text in messages)
    parts.append(f"<their_messages>\n{lines}\n</their_messages>")
    return "\n\n".join(parts)


def chronicle_prompt(lines, tones, now):
    """The evening chronicle of the day: lines are (time "HH:MM", name, text), tones {name: tone}."""
    parts = [f"<now>{now:%Y-%m-%d %H:%M}, Kyiv</now>", f"<task>\n{kb.ai_data.chronicle_task.strip()}\n</task>"]
    if tones:
        listed = "\n".join(f"{name}: {tone.strip()}" for name, tone in tones.items())
        parts.append(f"<people_tones>\n{listed}\n</people_tones>")
    log = "\n".join(f"{time} {name}: {shorten(text, CHRONICLE_TEXT_LENGTH)}" for time, name, text in lines)
    parts.append(f"<chat_log>\n{log}\n</chat_log>")
    return "\n\n".join(parts)


class ChatAI:
    """Claude in one chat, the bot's main one."""

    def __init__(self, chat_id, model, client):
        self.chat_id = int(chat_id)
        self.model = model
        self.client = client
        self.memory = ChatMemory()

    def serves(self, chat_id):
        return chat_id == self.chat_id

    async def answer(self, prompt):
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=MAX_TOKENS,
            # chat doesn't need long thinking
            output_config={"effort": "low"},
            system=system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            raise Refused
        text = extract_reply("".join(block.text for block in response.content if block.type == "text"))
        if not text:
            raise EmptyAnswer(response.stop_reason)
        return shorten(text, TELEGRAM_LIMIT)

    async def close(self):
        await self.client.close()


def create_ai(settings):
    """None when Claude is off: no API key, no main chat or the flag is off."""
    if not (settings.ai_enabled and settings.anthropic_api_key and settings.main_chat_id):
        return None
    client = AsyncAnthropic(api_key=settings.anthropic_api_key, timeout=TIMEOUT, max_retries=1)
    return ChatAI(settings.main_chat_id, settings.ai_model, client)
