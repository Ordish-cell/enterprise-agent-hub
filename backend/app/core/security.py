import re
from typing import Any

PII_PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "phone_cn": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "id_card_cn": re.compile(r"(?<!\d)\d{6}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[0-9Xx](?!\d)"),
}


def detect_sensitive_text(text: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for label, pattern in PII_PATTERNS.items():
        for match in pattern.finditer(text or ""):
            findings.append({"type": label, "match": match.group(0)})
    return findings


def redact_sensitive_text(text: str) -> str:
    redacted = text or ""
    redacted = PII_PATTERNS["email"].sub("[REDACTED_EMAIL]", redacted)
    redacted = PII_PATTERNS["phone_cn"].sub("[REDACTED_PHONE]", redacted)
    redacted = PII_PATTERNS["id_card_cn"].sub("[REDACTED_ID_CARD]", redacted)
    return redacted


def redact_dict(value: Any, sensitive_keys: set[str] | None = None) -> Any:
    sensitive_keys = sensitive_keys or {"phone", "email", "id_card", "bank_account"}
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if key.lower() in sensitive_keys:
                result[key] = "[REDACTED]"
            else:
                result[key] = redact_dict(child, sensitive_keys)
        return result
    if isinstance(value, list):
        return [redact_dict(item, sensitive_keys) for item in value]
    if isinstance(value, str):
        return redact_sensitive_text(value)
    return value
