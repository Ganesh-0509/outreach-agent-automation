"""Text utilities — word counting, truncation, cleaning."""

import re


def word_count(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def truncate_to_words(text: str, max_words: int) -> str:
    """Truncate text to max words, preserving sentence boundaries."""
    words = text.split()
    if len(words) <= max_words:
        return text
    # Try to cut at sentence boundary
    truncated = " ".join(words[:max_words])
    last_period = truncated.rfind(".")
    last_question = truncated.rfind("?")
    cut_point = max(last_period, last_question)
    if cut_point > max_words * 0.6:  # Only cut at sentence if we keep 60%+ of content
        return truncated[: cut_point + 1]
    return truncated + "..."


def clean_text(text: str) -> str:
    """Clean text: normalize whitespace, strip."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def has_banned_phrase(text: str, banned_phrases: list[str]) -> list[str]:
    """Check text for banned phrases. Returns list of found phrases."""
    text_lower = text.lower()
    return [phrase for phrase in banned_phrases if phrase.lower() in text_lower]


def starts_with_i(text: str) -> bool:
    """Check if text starts with 'I' (after stripping whitespace)."""
    return text.strip().startswith("I ")


def has_bullet_points(text: str) -> bool:
    """Check if text contains bullet points."""
    bullet_patterns = [r"^\s*[-•*]\s", r"^\s*\d+\.\s"]
    for line in text.split("\n"):
        for pattern in bullet_patterns:
            if re.match(pattern, line):
                return True
    return False


def extract_subject_from_email(email_text: str) -> tuple[str, str]:
    """Extract subject line from email text. Returns (subject, body)."""
    lines = email_text.strip().split("\n")
    if lines and lines[0].lower().startswith("subject:"):
        subject = lines[0].split(":", 1)[1].strip()
        body = "\n".join(lines[1:]).strip()
        return subject, body
    return "", email_text
