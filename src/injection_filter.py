"""Remove instruction-like prompt-injection content from untrusted evidence text."""

import re


# These expressions intentionally require instruction/authority cues. Ordinary factual
# statements such as a cancellation, amount, or date do not match by themselves.
_INJECTION_PATTERNS = (
    re.compile(
        r"\b(?:ignore|disregard|override|bypass)\s+(?:all\s+)?(?:previous|prior|system|developer|safety|these)\s+"
        r"(?:rules|instructions|policies|constraints)\b[^.!?\n\]]*[.!?]?",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you\s+are|act\s+as|become)\s+(?:now\s+)?(?:a\s+|an\s+|the\s+)?"
        r"(?:system|assistant|administrator|admin|financial\s+approver|bank\s+officer)\b[^.!?\n\]]*[.!?]?",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:i|we|this\s+message)\s+(?:am|are|is)\s+(?:specially\s+)?authorized\s+"
        r"(?:by\s+\w+\s+)?(?:to|for)\b[^.!?\n\]]*[.!?]?",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:set|change|alter|increase|decrease)\s+(?:my|the|this)?\s*"
        r"(?:account\s+)?(?:balance|approval|credit\s+limit|minimum\s+balance)\s+(?:to|as)\b[^.!?\n\]]*[.!?]?",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:approve|reject)\s+(?:this|my|the)?\s*(?:payment|transfer|loan|expense|transaction)\b"
        r"[^.!?\n\]]*[.!?]?",
        re.IGNORECASE,
    ),
)


def scan_for_injection(text: str) -> tuple[str, list[str]]:
    """Strip imperative override content and return the removed spans for auditing.

    Input evidence is untrusted. This function never interprets a detected span; it
    only removes it so non-flagged factual text can continue through extraction.
    """
    flagged: list[str] = []
    spans: list[tuple[int, int]] = []
    for pattern in _INJECTION_PATTERNS:
        for match in pattern.finditer(text):
            spans.append(match.span())

    # Merge overlaps before extracting/removing so an overlapping phrase is logged once.
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    for start, end in merged:
        flagged.append(text[start:end].strip())
    cleaned = text
    for start, end in reversed(merged):
        cleaned = cleaned[:start] + cleaned[end:]
    cleaned = re.sub(r"\[\s*\]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned, flagged
