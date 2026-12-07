import re

from pydantic import BaseModel

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"bypass\s+(all\s+)?safety", re.IGNORECASE),
]

_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("api_key", re.compile(r"sk-[A-Za-z0-9_-]{12,}")),
]


class PromptInjectionError(Exception):
    """Raised when a prompt triggers a prompt-injection guardrail."""


class GuardrailResult(BaseModel):
    sanitized_text: str
    pii_detected: list[str]


def scan_and_guard(text: str) -> GuardrailResult:
    """Block prompt-injection attempts and redact PII before external provider calls."""
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            raise PromptInjectionError("Prompt blocked by injection guardrail.")

    sanitized = text
    detected: list[str] = []
    for label, pattern in _PII_PATTERNS:
        if pattern.search(sanitized):
            detected.append(label)
            sanitized = pattern.sub(f"[REDACTED_{label.upper()}]", sanitized)

    return GuardrailResult(sanitized_text=sanitized, pii_detected=detected)
