"""Secret detection and masking.

This module is the security backbone of debugx: every collector output
passes through :func:`mask_value` before being written to a report when
``mask_secrets=True`` (the default). Masking is deliberately conservative
-- it is much better to over-mask a benign value than to leak a real
credential into an HTML file a developer might paste into a GitHub issue.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping, Sequence
from typing import Any

from debugx.constants import MASK_TOKEN, SECRET_KEY_ALLOWLIST, SECRET_KEY_SUBSTRINGS

#: Patterns matched against *values* regardless of their key name. These
#: catch secrets that leak through generic fields (e.g. a JWT pasted into
#: a "notes" environment variable).
_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key id
    re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*\S+"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),  # Google API key
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # OpenAI-style secret key
    re.compile(r"sk-ant-[A-Za-z0-9\-_]{20,}"),  # Anthropic API key
    re.compile(r"AIzaSy[0-9A-Za-z\-_]{33}"),  # Gemini API key
    re.compile(r"ghp_[A-Za-z0-9]{36}"),  # GitHub personal access token
    re.compile(r"gho_[A-Za-z0-9]{36}"),  # GitHub OAuth token
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),  # Slack token
    re.compile(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+"),  # JWT
    re.compile(r"(?i)bearer\s+[a-z0-9._\-]{10,}"),  # Bearer <token>
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(postgres|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s]+:[^@\s]+@\S+"),
    # Generic "key = value" / "key: value" / "key=value" forms in free text
    # (e.g. a log line reading "password=hunter2" or "token: abc123"), built
    # dynamically from the same sensitive-key substrings used for dict keys.
    re.compile(r"(?i)\b(" + "|".join(re.escape(s) for s in SECRET_KEY_SUBSTRINGS) + r")\w*\s*[:=]\s*\S+"),
)


def _is_key_allowlisted(key: str) -> bool:
    lowered = key.lower()
    return any(allowed in lowered for allowed in SECRET_KEY_ALLOWLIST)


def is_sensitive_key(key: Any) -> bool:
    """Return ``True`` if ``key`` looks like the name of a secret field."""
    if not isinstance(key, str):
        return False
    if _is_key_allowlisted(key):
        return False
    lowered = key.lower()
    return any(substring in lowered for substring in SECRET_KEY_SUBSTRINGS)


def contains_secret_pattern(value: str) -> bool:
    """Return ``True`` if ``value`` matches a known secret value pattern."""
    return any(pattern.search(value) for pattern in _VALUE_PATTERNS)


def mask_string(value: str) -> str:
    """Mask any known secret substrings inside a free-form string.

    Unlike :func:`mask_value`, this does not replace the whole string --
    it surgically redacts matched spans so log lines and tracebacks stay
    readable while embedded credentials are still removed.
    """
    masked = value
    for pattern in _VALUE_PATTERNS:
        masked = pattern.sub(MASK_TOKEN, masked)
    return masked


def mask_value(key: Any, value: Any, *, mask_secrets: bool = True) -> Any:
    """Mask ``value`` if ``key`` or the value itself looks sensitive.

    This is the recursive workhorse behind :func:`mask_object`. It handles
    plain scalars; container recursion is handled by the caller.
    """
    if not mask_secrets:
        return value
    if is_sensitive_key(key):
        return MASK_TOKEN
    if isinstance(value, str) and contains_secret_pattern(value):
        return mask_string(value)
    return value


def mask_object(obj: Any, *, mask_secrets: bool = True, _depth: int = 0) -> Any:
    """Recursively mask secrets in arbitrary Python data.

    Supports dicts, lists/tuples/sets, dataclass instances, and objects
    exposing ``__dict__``. Falls back to returning the object unchanged
    (or its masked string form) for anything else.

    Args:
        obj: The value to sanitise. Typically the raw output of a collector.
        mask_secrets: When ``False`` this function is a no-op passthrough,
            used when a caller has explicitly opted out of masking.
        _depth: Internal recursion guard against pathological cyclic
            structures; not intended to be passed by callers.

    Returns:
        A deep, masked copy of ``obj``. The input is never mutated.
    """
    if not mask_secrets or _depth > 25:
        return obj

    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        obj = dataclasses.asdict(obj)

    if isinstance(obj, Mapping):
        result: dict[Any, Any] = {}
        for k, v in obj.items():
            if is_sensitive_key(k):
                result[k] = MASK_TOKEN
            else:
                result[k] = mask_object(v, mask_secrets=mask_secrets, _depth=_depth + 1)
        return result

    if isinstance(obj, (list, tuple, set, frozenset)):
        masked_items = [mask_object(item, mask_secrets=mask_secrets, _depth=_depth + 1) for item in obj]
        if isinstance(obj, tuple):
            return tuple(masked_items)
        if isinstance(obj, set):
            return (
                set(masked_items)
                if all(isinstance(i, (int, float, str, bool)) for i in masked_items)
                else masked_items
            )
        if isinstance(obj, frozenset):
            return masked_items
        return masked_items

    if isinstance(obj, str):
        return mask_string(obj) if contains_secret_pattern(obj) else obj

    if isinstance(obj, (int, float, bool)) or obj is None:
        return obj

    if hasattr(obj, "__dict__"):
        return mask_object(vars(obj), mask_secrets=mask_secrets, _depth=_depth + 1)

    if isinstance(obj, Sequence):
        return [mask_object(item, mask_secrets=mask_secrets, _depth=_depth + 1) for item in obj]

    return str(obj)


def mask_environment(env: Mapping[str, str], *, mask_secrets: bool = True) -> dict[str, str]:
    """Convenience wrapper for masking an ``os.environ``-like mapping."""
    masked: dict[str, str] = mask_object(dict(env), mask_secrets=mask_secrets)
    return masked
