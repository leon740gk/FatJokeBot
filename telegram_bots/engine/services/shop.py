"""/shop: what BP buy. Prices are here, the names and descriptions in texts.py of the bot."""

from telegram_bots.engine.content import kb
from telegram_bots.engine.services.people import is_visible

# item codes, as kept in Purchases.item
ROAST = "roast"
TITLE = "title"
SHIELD = "shield"
BRIBE = "bribe"

PRICES = {ROAST: 30, TITLE: 50, SHIELD: 40, BRIBE: 15}
TITLE_LENGTH = 32
# messages of the one roasted that Claude gets to work with
ROAST_MESSAGES = 30


def format_shop(balance):
    texts = kb.texts
    lines = [texts.shop_title.format(balance=balance)]
    lines += [line.format(price=PRICES[code]) for code, line in texts.shop_items.items()]
    lines.append(texts.shop_footer)
    return "\n".join(lines)


def check_price(item, balance):
    """Why the item can't be bought for this balance, or None."""
    price = PRICES[item]
    if balance < price:
        return kb.texts.shop_no_money.format(price=price, balance=balance)
    return None


def clean_title(text):
    """The title as it will show in /me, or None when it is empty, invisible or too long."""
    title = " ".join((text or "").split())
    if not is_visible(title) or len(title) > TITLE_LENGTH:
        return None
    return title
