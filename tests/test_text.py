"""Tests for text utilities."""

from src.utils.text import (
    word_count,
    truncate_to_words,
    has_banned_phrase,
    starts_with_i,
    has_bullet_points,
)


def test_word_count():
    assert word_count("hello world") == 2
    assert word_count("one") == 1
    assert word_count("") == 0
    assert word_count("  spaces  everywhere  ") == 2


def test_truncate_preserves_sentences():
    text = "This is sentence one. This is sentence two. This is sentence three that is very long and goes on."
    result = truncate_to_words(text, 10)
    assert len(result.split()) <= 12  # Allow some tolerance for sentence boundary


def test_has_banned_phrase():
    phrases = ["I hope this message finds you well", "Best regards"]
    assert has_banned_phrase("I hope this message finds you well today", phrases) == ["I hope this message finds you well"]
    assert has_banned_phrase("Hello there", phrases) == []


def test_starts_with_i():
    assert starts_with_i("I noticed your company") is True
    assert starts_with_i("Hey there") is False
    assert starts_with_i("  I think so") is True


def test_has_bullet_points():
    assert has_bullet_points("- item one\n- item two") is True
    assert has_bullet_points("1. First item\n2. Second item") is True
    assert has_bullet_points("No bullets here.") is False
