"""Redact credentials and tokens from logs and error messages."""

import re
from typing import Iterable

REDACTED = "[REDACTED]"

_URL_USERINFO_RE = re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)([^\s/@]+)@")
_BEARER_RE = re.compile(r"(?i)\b(Bearer)\s+[A-Za-z0-9._~+/=-]+")
_KV_SECRET_RE = re.compile(
    r"(?i)\b(api[_-]?key|apikey|access[_-]?token|token|secret|password|passwd|pwd)"
    r"(\s*[:=]\s*['\"]?)([^\s,;'\"&]+)"
)
_QUERY_SECRET_RE = re.compile(
    r"(?i)([?&](?:key|api[_-]?key|token|access[_-]?token)=)[^&\s]+"
)
_OPENAI_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_GOOGLE_KEY_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")


def redact_sensitive(text: object, secrets: Iterable[object] = ()) -> str:
    """Return *text* with known secrets and common credential patterns masked."""
    safe = str(text)
    for secret in sorted(
        {str(item) for item in secrets if item}, key=len, reverse=True
    ):
        safe = safe.replace(secret, REDACTED)
    safe = _URL_USERINFO_RE.sub(r"\1" + REDACTED + "@", safe)
    safe = _BEARER_RE.sub(r"\1 " + REDACTED, safe)
    safe = _QUERY_SECRET_RE.sub(r"\1" + REDACTED, safe)
    safe = _KV_SECRET_RE.sub(r"\1\2" + REDACTED, safe)
    safe = _OPENAI_KEY_RE.sub(REDACTED, safe)
    safe = _GOOGLE_KEY_RE.sub(REDACTED, safe)
    return safe
