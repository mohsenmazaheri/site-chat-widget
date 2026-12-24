"""Text normalisation shared by indexing and querying (Persian and English)."""

import re

_CHAR_MAP = str.maketrans(
    {
        "ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا",
        "\u200c": " ",  # zero-width non-joiner: "کفش‌ها" -> "کفش ها"
        "\u0640": None,  # tatweel
        **{chr(0x06F0 + i): str(i) for i in range(10)},  # Persian digits
        **{chr(0x0660 + i): str(i) for i in range(10)},  # Arabic digits
    }
)
_DIACRITICS = re.compile("[\u064b-\u0652\u0670]")
_TOKEN = re.compile(r"\w+", re.UNICODE)

STOPWORDS = frozenset(
    """a an and are as at be by can do does for from have how i in is it me my of on or the to
    what which with you your
    از است اگر ان اون این ایا با باشه باید برای بر به تا چه چطور چطوری چند چی چیه خود داره دارد
    دارید دارین در را رو شما شود کدام کنم کنید که ما من می میشه میخوام نمی ها های هست هم هستش و یا یک
    یه""".split()
)


def normalize(text: str) -> str:
    return _DIACRITICS.sub("", text.translate(_CHAR_MAP)).lower()


def query_terms(text: str) -> list[str]:
    """Meaningful, de-duplicated tokens. Falls back to all tokens if only stopwords remain."""
    tokens = list(dict.fromkeys(_TOKEN.findall(normalize(text))))
    useful = [t for t in tokens if t not in STOPWORDS and (len(t) > 1 or t.isdigit())]
    return useful or tokens
