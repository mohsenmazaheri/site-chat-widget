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


_PERSIAN_SUFFIX = re.compile("(?:هایمان|هایتان|هایشان|هاتون|هامون|هاشون|هایی|های|هام|هات|هاش|ها|تون|مون|شون)$")


def stem(token: str) -> str:
    """Strip plural and possessive endings. Used on both sides, so it only has to be consistent."""
    if token.isascii():
        if len(token) > 4 and token.endswith("ies"):
            return token[:-3] + "y"
        if len(token) > 4 and token.endswith(("sses", "shes", "ches", "xes")):
            return token[:-2]
        if len(token) > 3 and token.endswith("s") and not token.endswith(("ss", "us", "is")):
            return token[:-1]
        return token
    short = _PERSIAN_SUFFIX.sub("", token)
    return short if len(short) >= 3 else token


def index_text(text: str) -> str:
    """The form of a text that goes into the full-text index."""
    return " ".join(stem(t) for t in _TOKEN.findall(normalize(text)))


def query_terms(text: str) -> list[str]:
    """Meaningful, de-duplicated, stemmed tokens. Falls back to all tokens if only stopwords remain."""
    tokens = list(dict.fromkeys(_TOKEN.findall(normalize(text))))
    useful = [t for t in tokens if t not in STOPWORDS and (len(t) > 1 or t.isdigit())]
    return list(dict.fromkeys(stem(t) for t in useful or tokens))
