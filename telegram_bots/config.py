import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _flag(value, default=False):
    value = (value or "").strip().lower()
    if not value:
        return default
    return value in ("1", "true", "yes", "on")


def env_prefix(bot):
    """fat_joke -> FAT_JOKE: every setting of the bot in .env starts with it, e.g. FAT_JOKE_BOT_TOKEN."""
    return bot.upper()


def _default_db_path(bot):
    # FatJoke keeps the file name it had before there were several bots
    name = "my_database.db" if bot == "fat_joke" else f"{bot}.db"
    return str(PROJECT_ROOT / "telegram_bots" / "db_sqlite" / name)


def _default_backup_dir(bot):
    return str(PROJECT_ROOT / "backups" if bot == "fat_joke" else PROJECT_ROOT / "backups" / bot)


@dataclass(frozen=True)
class Settings:
    bot: str  # the bot's folder in telegram_bots/knowledge_base, e.g. "fat_joke"
    token: str = ""
    main_chat_id: str = ""
    db_path: str = ":memory:"
    backup_dir: str = ""
    log_level: str = "INFO"
    # minutes to answer a quiz question before it closes
    quiz_answer_minutes: int = 15
    # quiz questions every 20 minutes; off while the chat is small, /quiz still works
    quiz_schedule_enabled: bool = False
    # how many /quiz questions one person can call a day (Kyiv time), 0 means no limit
    quiz_daily_limit: int = 20
    # Kyiv time hours without scheduled questions, "0-8" means from 00:00 to 07:59; empty turns quiet hours off
    quiz_quiet_hours: str = "0-8"
    # "we miss you" roll call of inactive members, was switched off in the old version
    miss_you_enabled: bool = False
    # a quote from the /save quote book in the main chat at 19:00 Kyiv time, skipped while the book is empty
    quote_of_the_day_enabled: bool = True
    # a "Кто из нас…" poll in the main chat every day at 12:00 Kyiv time; /who works anyway
    who_poll_enabled: bool = True
    # the weekly summary in the main chat on Sundays at 20:00 Kyiv time
    weekly_summary_enabled: bool = True
    # the top 3 by XP earned in the past month, for a giveaway, in the main chat on the 1st at 12:00 Kyiv time
    monthly_summary_enabled: bool = True
    # birthday greetings in the main chat at 09:00 Kyiv time; /birthday and /birthdays work anyway
    birthdays_enabled: bool = True
    # gaming news in the main chat at 10:00 Kyiv time, for a bot with feeds in its news_data.py
    news_enabled: bool = True
    # the chat games, each only for a bot with its content in chat_games_data.py (Kyiv time):
    # the question of the day at 14:00, a "Це чи те" poll at 16:00, a riddle at 17:00, "Сьогодні граю в…" at 18:30
    daily_question_enabled: bool = True
    this_or_that_enabled: bool = True
    riddles_enabled: bool = True
    tonight_poll_enabled: bool = True
    # the bot now and then puts a reaction on a message, for a bot with message_reactions in reaction_data.py
    reactions_enabled: bool = True
    # /anon in a private chat with the bot posts the text to the main chat without a name
    anon_enabled: bool = False
    # Claude answers /ask, mentions and replies in the main chat; off without an API key
    ai_enabled: bool = True
    anthropic_api_key: str = field(default="", repr=False)
    ai_model: str = "claude-haiku-5-5"
    # answers a day (Kyiv time) for one person and for the whole chat, 0 means no limit
    ai_daily_limit: int = 20
    ai_chat_daily_limit: int = 100
    # Claude's sarcastic chronicle of the day in the main chat at 22:00 Kyiv time, needs Claude on
    chronicle_enabled: bool = False

    @property
    def env_prefix(self):
        return env_prefix(self.bot)


def load_settings(bot, environ=None):
    """Settings of one bot from .env, all named <PREFIX>_..., see .env.example."""
    environ = os.environ if environ is None else environ
    prefix = env_prefix(bot)

    def get(name, default=""):
        return environ.get(f"{prefix}_{name}", default)

    return Settings(
        bot=bot,
        token=get("BOT_TOKEN"),
        main_chat_id=get("MAIN_CHAT_ID"),
        db_path=get("DB_PATH") or _default_db_path(bot),
        backup_dir=get("BACKUP_DIR") or _default_backup_dir(bot),
        log_level=get("LOG_LEVEL", "INFO").upper(),
        quiz_answer_minutes=int(get("QUIZ_ANSWER_MINUTES") or 15),
        quiz_schedule_enabled=_flag(get("QUIZ_SCHEDULE_ENABLED")),
        quiz_daily_limit=int(get("QUIZ_DAILY_LIMIT") or 20),
        quiz_quiet_hours=get("QUIZ_QUIET_HOURS", "0-8"),
        miss_you_enabled=_flag(get("MISS_YOU_ENABLED")),
        quote_of_the_day_enabled=_flag(get("QUOTE_OF_THE_DAY_ENABLED"), default=True),
        who_poll_enabled=_flag(get("WHO_POLL_ENABLED"), default=True),
        weekly_summary_enabled=_flag(get("WEEKLY_SUMMARY_ENABLED"), default=True),
        monthly_summary_enabled=_flag(get("MONTHLY_SUMMARY_ENABLED"), default=True),
        birthdays_enabled=_flag(get("BIRTHDAYS_ENABLED"), default=True),
        news_enabled=_flag(get("NEWS_ENABLED"), default=True),
        daily_question_enabled=_flag(get("DAILY_QUESTION_ENABLED"), default=True),
        this_or_that_enabled=_flag(get("THIS_OR_THAT_ENABLED"), default=True),
        riddles_enabled=_flag(get("RIDDLES_ENABLED"), default=True),
        tonight_poll_enabled=_flag(get("TONIGHT_POLL_ENABLED"), default=True),
        reactions_enabled=_flag(get("REACTIONS_ENABLED"), default=True),
        anon_enabled=_flag(get("ANON_ENABLED")),
        ai_enabled=_flag(get("AI_ENABLED"), default=True),
        # one key for every bot, or a bot's own
        anthropic_api_key=get("ANTHROPIC_API_KEY") or environ.get("ANTHROPIC_API_KEY", ""),
        ai_model=get("AI_MODEL") or "claude-haiku-5-5",
        ai_daily_limit=int(get("AI_DAILY_LIMIT") or 20),
        ai_chat_daily_limit=int(get("AI_CHAT_DAILY_LIMIT") or 100),
        chronicle_enabled=_flag(get("CHRONICLE_ENABLED")),
    )


def require_token(settings):
    if not settings.token:
        raise RuntimeError(
            f"{settings.env_prefix}_BOT_TOKEN is not set, add it to {PROJECT_ROOT / '.env'} (see .env.example)"
        )
    return settings.token
