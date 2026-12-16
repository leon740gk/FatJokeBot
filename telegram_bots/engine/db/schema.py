import json

from telegram_bots.engine.db.quiz import LEGACY_DISCIPLINE
from telegram_bots.engine.services.people import SERVICE_IDS

USERS_TABLE = """
CREATE TABLE IF NOT EXISTS Users (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    username TEXT,
    iq_level INTEGER,
    last_message_date TEXT,
    activity_delta INTEGER,
    questionare_done TEXT,
    DOB TEXT,
    in_chat INTEGER NOT NULL DEFAULT 1,
    left_at TEXT
)
"""

ANSWERS_TABLE = """
CREATE TABLE IF NOT EXISTS Answers (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER NOT NULL,
    discipline TEXT NOT NULL,
    question_number INTEGER NOT NULL,
    is_correct INTEGER NOT NULL,
    season INTEGER NOT NULL DEFAULT 1,
    answered_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (telegram_id, discipline, season, question_number)
)
"""

QUIZ_MESSAGES_TABLE = """
CREATE TABLE IF NOT EXISTS QuizMessages (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    discipline TEXT NOT NULL,
    question_number INTEGER NOT NULL,
    answered_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    season INTEGER NOT NULL DEFAULT 1,
    closed_at TEXT,
    asked_by INTEGER,
    UNIQUE (chat_id, message_id)
)
"""

SEASONS_TABLE = """
CREATE TABLE IF NOT EXISTS Seasons (
    discipline TEXT NOT NULL,
    number INTEGER NOT NULL,
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT,
    PRIMARY KEY (discipline, number)
)
"""

SETTINGS_TABLE = """
CREATE TABLE IF NOT EXISTS Settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
"""


QUOTES_TABLE = """
CREATE TABLE IF NOT EXISTS Quotes (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    author_id INTEGER,
    author_name TEXT NOT NULL,
    author_username TEXT,
    text TEXT NOT NULL,
    said_on TEXT NOT NULL,
    saved_by INTEGER NOT NULL,
    saved_at TEXT DEFAULT CURRENT_TIMESTAMP,
    shown_at TEXT,
    UNIQUE (chat_id, message_id)
)
"""

FAT_DAYS_TABLE = """
CREATE TABLE IF NOT EXISTS FatDays (
    chat_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    telegram_id INTEGER NOT NULL,
    PRIMARY KEY (chat_id, day)
)
"""

PARTIES_TABLE = """
CREATE TABLE IF NOT EXISTS Parties (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    created_by INTEGER NOT NULL,
    comment TEXT,
    size INTEGER NOT NULL DEFAULT 5,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    gathered_at TEXT,
    UNIQUE (chat_id, message_id)
)
"""

PARTY_MEMBERS_TABLE = """
CREATE TABLE IF NOT EXISTS PartyMembers (
    party_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    username TEXT,
    joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (party_id, telegram_id)
)
"""

LOOT_TABLE = """
CREATE TABLE IF NOT EXISTS Loot (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    points INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    taken_by INTEGER,
    taken_at TEXT,
    UNIQUE (chat_id, message_id)
)
"""

ACHIEVEMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS Achievements (
    telegram_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    unlocked_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (telegram_id, code)
)
"""

MESSAGE_COUNTS_TABLE = """
CREATE TABLE IF NOT EXISTS MessageCounts (
    chat_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, telegram_id, day)
)
"""

WHO_POLLS_TABLE = """
CREATE TABLE IF NOT EXISTS WhoPolls (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    options TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,
    UNIQUE (chat_id, message_id)
)
"""

DUELS_TABLE = """
CREATE TABLE IF NOT EXISTS Duels (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER,
    challenger INTEGER NOT NULL,
    opponent INTEGER NOT NULL,
    discipline TEXT,
    question_number INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    started_at REAL,
    challenger_option INTEGER,
    challenger_seconds REAL,
    opponent_option INTEGER,
    opponent_seconds REAL,
    winner INTEGER,
    points INTEGER NOT NULL DEFAULT 0
)
"""

DUEL_BETS_TABLE = """
CREATE TABLE IF NOT EXISTS DuelBets (
    duel_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    side INTEGER NOT NULL,
    amount INTEGER NOT NULL,
    payout INTEGER,
    PRIMARY KEY (duel_id, telegram_id)
)
"""

NEWS_SENT_TABLE = """
CREATE TABLE IF NOT EXISTS NewsSent (
    chat_id INTEGER NOT NULL,
    link TEXT NOT NULL,
    sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (chat_id, link)
)
"""

THIS_OR_THAT_TABLE = """
CREATE TABLE IF NOT EXISTS ThisOrThat (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    number INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
"""

DAILY_QUESTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS DailyQuestions (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    number INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (chat_id, message_id)
)
"""

DAILY_ANSWERS_TABLE = """
CREATE TABLE IF NOT EXISTS DailyAnswers (
    question_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    points INTEGER NOT NULL,
    answered_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (question_id, telegram_id)
)
"""

RIDDLES_TABLE = """
CREATE TABLE IF NOT EXISTS Riddles (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    number INTEGER NOT NULL,
    started_at REAL NOT NULL,
    hints_shown INTEGER NOT NULL DEFAULT 0,
    solved_by INTEGER,
    points INTEGER NOT NULL DEFAULT 0,
    closed_at TEXT
)
"""

ANON_MESSAGES_TABLE = """
CREATE TABLE IF NOT EXISTS AnonMessages (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL
)
"""

AI_REQUESTS_TABLE = """
CREATE TABLE IF NOT EXISTS AiRequests (
    chat_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, telegram_id, day)
)
"""

PURCHASES_TABLE = """
CREATE TABLE IF NOT EXISTS Purchases (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    item TEXT NOT NULL,
    price INTEGER NOT NULL,
    day TEXT NOT NULL,
    detail TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
"""

PREDICTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS Predictions (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER,
    author INTEGER NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    outcome TEXT,
    resolved_at TEXT
)
"""

PREDICTION_BETS_TABLE = """
CREATE TABLE IF NOT EXISTS PredictionBets (
    prediction_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    side INTEGER NOT NULL,
    amount INTEGER NOT NULL,
    payout INTEGER,
    PRIMARY KEY (prediction_id, telegram_id)
)
"""

CHAT_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS ChatLog (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    telegram_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    username TEXT,
    text TEXT NOT NULL,
    sent_at TEXT DEFAULT CURRENT_TIMESTAMP
)
"""

TABLES = (
    USERS_TABLE,
    ANSWERS_TABLE,
    QUIZ_MESSAGES_TABLE,
    SEASONS_TABLE,
    SETTINGS_TABLE,
    QUOTES_TABLE,
    FAT_DAYS_TABLE,
    PARTIES_TABLE,
    PARTY_MEMBERS_TABLE,
    LOOT_TABLE,
    ACHIEVEMENTS_TABLE,
    MESSAGE_COUNTS_TABLE,
    WHO_POLLS_TABLE,
    DUELS_TABLE,
    DUEL_BETS_TABLE,
    NEWS_SENT_TABLE,
    THIS_OR_THAT_TABLE,
    DAILY_QUESTIONS_TABLE,
    DAILY_ANSWERS_TABLE,
    RIDDLES_TABLE,
    ANON_MESSAGES_TABLE,
    AI_REQUESTS_TABLE,
    PURCHASES_TABLE,
    PREDICTIONS_TABLE,
    PREDICTION_BETS_TABLE,
    CHAT_LOG_TABLE,
)


def init_schema(db):
    for table in TABLES:
        db.execute(table)
    _add_seasons_to_old_tables(db)
    _migrate_legacy_answers(db)
    if "in_chat" not in _columns(db, "Users"):
        # added 2026-10-31; everyone counts as a member until /members or a leave says otherwise
        db.execute("ALTER TABLE Users ADD COLUMN in_chat INTEGER NOT NULL DEFAULT 1")
    if "left_at" not in _columns(db, "Users"):
        # added 2026-12-16; those who left before have no date
        db.execute("ALTER TABLE Users ADD COLUMN left_at TEXT")
    if "asked_by" not in _columns(db, "QuizMessages"):
        # added 2026-11-02; older questions have no owner, anyone could answer them
        db.execute("ALTER TABLE QuizMessages ADD COLUMN asked_by INTEGER")
    if "size" not in _columns(db, "Parties"):
        # added 2026-11-04; every party was for five before
        db.execute("ALTER TABLE Parties ADD COLUMN size INTEGER NOT NULL DEFAULT 5")
    _remove_service_accounts(db)


def _remove_service_accounts(db):
    # until 2026-11-25 "Telegram" and "Group" got into Users and were picked like any member;
    # FatDays too, a day whose fatty isn't in Users would look free but couldn't be claimed
    for user_id in SERVICE_IDS:
        db.execute("DELETE FROM Users WHERE telegram_id = ?", (user_id,))
        db.execute("DELETE FROM FatDays WHERE telegram_id = ?", (user_id,))


def _columns(db, table):
    return {row[1] for row in db.fetch_all(f"PRAGMA table_info({table})")}


def _add_seasons_to_old_tables(db):
    # tables created before seasons existed (2026-10-28); everything in them belongs to season 1
    if "season" not in _columns(db, "Answers"):
        # the unique key changes too, and SQLite can only do that by rebuilding the table
        db.execute(ANSWERS_TABLE.replace("Answers", "Answers_new"))
        db.execute(
            """
            INSERT INTO Answers_new (id, telegram_id, discipline, question_number, is_correct, answered_at)
            SELECT id, telegram_id, discipline, question_number, is_correct, answered_at FROM Answers
            """
        )
        db.execute("DROP TABLE Answers")
        db.execute("ALTER TABLE Answers_new RENAME TO Answers")
    quiz_message_columns = _columns(db, "QuizMessages")
    if "season" not in quiz_message_columns:
        db.execute("ALTER TABLE QuizMessages ADD COLUMN season INTEGER NOT NULL DEFAULT 1")
    if "closed_at" not in quiz_message_columns:
        db.execute("ALTER TABLE QuizMessages ADD COLUMN closed_at TEXT")
        # old answered questions are closed already
        db.execute("UPDATE QuizMessages SET closed_at = created_at WHERE answered_by IS NOT NULL")


def _migrate_legacy_answers(db):
    # Users.questionare_done kept bare question numbers without a discipline,
    # so the old correct answers are moved over under a separate "legacy" discipline
    for user_id, questionare_done in db.fetch_all("SELECT telegram_id, questionare_done FROM Users"):
        for question_number in json.loads(questionare_done or "[]"):
            db.execute(
                """
                INSERT OR IGNORE INTO Answers (telegram_id, discipline, question_number, is_correct)
                VALUES (?, ?, ?, 1)
                """,
                (user_id, LEGACY_DISCIPLINE, int(question_number)),
            )
