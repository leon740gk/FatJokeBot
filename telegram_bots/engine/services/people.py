import unicodedata

# accounts Telegram itself writes from: channel posts in the linked group, anonymous admins and channels;
# not all of them have is_bot set
SERVICE_IDS = (
    777000,  # Telegram
    1087968824,  # GroupAnonymousBot, shows up as "Group"
    136817688,  # Channel_Bot, shows up as "Channel"
)


def is_person(user):
    """Whether the Telegram user can take part in the chat's games, i.e. is no bot and no service account."""
    return not user.is_bot and user.id not in SERVICE_IDS


def mention(name, username):
    """How the bot names a chat member in plain text: "Alex (@alex)", or just the name."""
    return f"{name} (@{username})" if username else name


# letters that take up no visible space; some people make their name of them so that it looks empty
INVISIBLE = {"\u115f", "\u1160", "\u3164", "\uffa0", "\u2800"}


def is_visible(name):
    """Whether the name shows anything: not only spaces, zero-width marks or Hangul fillers."""
    return any(
        not char.isspace() and char not in INVISIBLE and unicodedata.category(char) != "Cf" for char in name or ""
    )


def shown_name(name, username, user_id):
    """The name, or the username when the name is empty or invisible."""
    return name if is_visible(name) else username or str(user_id)


def display_name(user):
    return shown_name(user.first_name, user.username, user.id)
