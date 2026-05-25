"""Message quality validators — non-LLM checks."""

from dataclasses import dataclass, field

from .text import (
    word_count,
    has_banned_phrase,
    starts_with_i,
    has_bullet_points,
)


@dataclass
class CheckResult:
    name: str
    passed: bool
    message: str = ""


@dataclass
class ValidationResult:
    passed: bool
    score: float  # 0-100
    checks: list[CheckResult] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


class MessageValidator:
    """Validates outreach messages against quality rules."""

    def __init__(self, banned_phrases: list[str] = None):
        self.banned_phrases = banned_phrases or []

    def validate_linkedin_dm(self, dm_text: str) -> ValidationResult:
        """Validate a LinkedIn DM against all rules."""
        checks = []

        # Word count check
        wc = word_count(dm_text)
        checks.append(CheckResult(
            "word_count",
            wc <= 120,
            f"Word count: {wc}/120"
        ))

        # No "I" opener
        checks.append(CheckResult(
            "no_i_opener",
            not starts_with_i(dm_text),
            "DM should not start with 'I'"
        ))

        # No bullet points
        checks.append(CheckResult(
            "no_bullets",
            not has_bullet_points(dm_text),
            "DM should not contain bullet points"
        ))

        # No banned phrases
        banned_found = has_banned_phrase(dm_text, self.banned_phrases)
        checks.append(CheckResult(
            "no_banned_phrases",
            len(banned_found) == 0,
            f"Banned phrases found: {banned_found}" if banned_found else "No banned phrases"
        ))

        # Not empty
        checks.append(CheckResult(
            "not_empty",
            len(dm_text.strip()) > 20,
            "DM is too short"
        ))

        # Calculate score
        passed_count = sum(1 for c in checks if c.passed)
        score = (passed_count / len(checks)) * 100
        issues = [c.message for c in checks if not c.passed]

        return ValidationResult(
            passed=score >= 60,
            score=score,
            checks=checks,
            issues=issues,
        )

    def validate_cold_email(self, subject: str, body: str) -> ValidationResult:
        """Validate a cold email against all rules."""
        checks = []

        # Word count (body only)
        wc = word_count(body)
        checks.append(CheckResult(
            "word_count",
            wc <= 200,
            f"Word count: {wc}/200"
        ))

        # Subject not empty
        checks.append(CheckResult(
            "subject_not_empty",
            len(subject.strip()) > 5,
            "Subject line is too short"
        ))

        # Subject not generic
        generic_subjects = [
            "internship opportunity",
            "job application",
            "seeking opportunity",
            "interested in",
        ]
        is_generic = any(g in subject.lower() for g in generic_subjects)
        checks.append(CheckResult(
            "subject_not_generic",
            not is_generic,
            "Subject line is too generic"
        ))

        # No "I" opener
        checks.append(CheckResult(
            "no_i_opener",
            not starts_with_i(body),
            "Email body should not start with 'I'"
        ))

        # No bullet points
        checks.append(CheckResult(
            "no_bullets",
            not has_bullet_points(body),
            "Email body should not contain bullet points"
        ))

        # No banned phrases
        combined = f"{subject} {body}"
        banned_found = has_banned_phrase(combined, self.banned_phrases)
        checks.append(CheckResult(
            "no_banned_phrases",
            len(banned_found) == 0,
            f"Banned phrases found: {banned_found}" if banned_found else "No banned phrases"
        ))

        # Not empty
        checks.append(CheckResult(
            "body_not_empty",
            len(body.strip()) > 50,
            "Email body is too short"
        ))

        # Calculate score
        passed_count = sum(1 for c in checks if c.passed)
        score = (passed_count / len(checks)) * 100
        issues = [c.message for c in checks if not c.passed]

        return ValidationResult(
            passed=score >= 60,
            score=score,
            checks=checks,
            issues=issues,
        )
