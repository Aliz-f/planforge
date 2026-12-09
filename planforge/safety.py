"""Small shared configured-credential guard for JSON/text boundaries.

This is not a general secret detector. Unknown sensitive data must never be
submitted; journal redaction and local file permissions are separate controls.
"""
import json


def contains_configured_secret(value, secret: str) -> bool:
    """Detect a literal or JSON-escaped configured credential.

    Accept visible text or JSON-compatible data, including object keys. Check
    both ASCII and Unicode serialization spellings so a quote, backslash or
    non-ASCII credential cannot evade a check simply through JSON encoding.
    Callers still enforce payload size, shape and supported value types.
    """
    if not secret:
        return False
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return any(spelling in text for spelling in {
        secret,
        json.dumps(secret, ensure_ascii=False)[1:-1],
        json.dumps(secret, ensure_ascii=True)[1:-1],
    })
