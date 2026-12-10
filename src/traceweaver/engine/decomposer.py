from __future__ import annotations

import re

_NEGATION_WORDS: frozenset[str] = frozenset(
    {"not", "never", "no", "none", "zero", "without", "neither", "nor", "cannot"}
)


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())


def has_negation(text: str) -> bool:
    tokens = set(tokenize(text))
    return bool(tokens & _NEGATION_WORDS)


def decompose_claims(generated_text: str) -> list[str]:
    raw_parts = re.split(r"(?<=[.!?])\s+|;\s+", generated_text.strip())
    clauses: list[str] = []
    for part in raw_parts:
        subparts = re.split(r"\b(?:however|whereas|although)\b", part, flags=re.IGNORECASE)
        for sub in subparts:
            cleaned = sub.strip(" ,.;")
            if len(cleaned) >= 8:
                clauses.append(cleaned)
    return clauses


def extract_entities(sentence: str) -> tuple[str, ...]:
    matches = re.findall(r"\b[A-Z][a-zA-Z0-9_-]{2,}\b", sentence)
    seen: list[str] = []
    for item in matches:
        if item not in seen:
            seen.append(item)
    return tuple(seen)


def extract_numbers(sentence: str) -> tuple[float, ...]:
    return tuple(float(raw) for raw in re.findall(r"-?\d+(?:\.\d+)?", sentence))