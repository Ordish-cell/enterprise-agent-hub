import re
from collections import Counter

# English words, numbers and single CJK characters. This keeps Chinese search usable
# without requiring jieba or external segmentation services.
TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")
STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "for", "with", "is", "are",
    "我", "的", "了", "和", "与", "及", "并", "请", "帮", "根据", "一个", "这个", "那个",
}


def tokenize(text: str) -> list[str]:
    tokens = [match.group(0).lower() for match in TOKEN_RE.finditer(text or "")]
    return [token for token in tokens if token and token not in STOPWORDS]


def keyword_counts(text: str) -> Counter:
    return Counter(tokenize(text))


def top_keywords(text: str, limit: int = 20) -> list[str]:
    return [token for token, _ in keyword_counts(text).most_common(limit)]
