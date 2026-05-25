"""Tests for message validators."""

from src.utils.validators import MessageValidator


def test_dm_passes_all_checks():
    validator = MessageValidator(
        banned_phrases=["I hope this message finds you well", "I am a passionate"]
    )
    dm = "Hey — noticed Razorpay just launched their new checkout SDK. I've been building something similar with FastAPI for CampusSync and hit the same latency issues you described. How are you handling the async webhook pipeline? Would love to compare approaches."
    result = validator.validate_linkedin_dm(dm)
    assert result.passed is True
    assert result.score == 100


def test_dm_fails_word_count():
    validator = MessageValidator()
    # Create a DM that's way over 120 words AND starts with "I" to trigger multiple failures
    dm = "I " + " ".join(["word"] * 130)
    result = validator.validate_linkedin_dm(dm)
    # Should fail word count check
    word_check = [c for c in result.checks if c.name == "word_count"][0]
    assert word_check.passed is False
    assert result.score < 100


def test_dm_fails_i_opener():
    validator = MessageValidator()
    dm = "I noticed your company is doing interesting work with AI and I wanted to reach out because I am building something similar"
    result = validator.validate_linkedin_dm(dm)
    # Should fail on "I" opener
    assert any("no_i_opener" in c.name for c in result.checks if not c.passed)


def test_dm_fails_banned_phrases():
    validator = MessageValidator(
        banned_phrases=["I hope this message finds you well"]
    )
    dm = "I hope this message finds you well. I wanted to reach out about your company's work in the AI space and discuss potential opportunities."
    result = validator.validate_linkedin_dm(dm)
    # Should detect banned phrase and "I" opener
    banned_check = [c for c in result.checks if c.name == "no_banned_phrases"][0]
    assert banned_check.passed is False
    i_check = [c for c in result.checks if c.name == "no_i_opener"][0]
    assert i_check.passed is False


def test_email_passes():
    validator = MessageValidator(
        banned_phrases=["I hope this message finds you well"]
    )
    subject = "FastAPI cold-start latency — solved it differently"
    body = "Hey — saw your blog on scaling FastAPI workers. I've been dealing with the same problem in CampusSync (career intelligence platform for Indian engineering students). Built the inference layer with scikit-learn + ONNX and the cold-start on Render's free tier was brutal. Ended up pre-loading models at startup with a health check warm-up. Would love to hear how you approached it — got 15 minutes this week? github.com/Ganesh-0509"
    result = validator.validate_cold_email(subject, body)
    assert result.passed is True


def test_email_fails_generic_subject():
    validator = MessageValidator()
    subject = "Internship opportunity at your company"
    body = "Hello, I am writing to express my interest in the internship opportunity at your company. I believe my skills would be a great fit for your team and I am eager to contribute."
    result = validator.validate_cold_email(subject, body)
    # Should detect generic subject
    subject_check = [c for c in result.checks if c.name == "subject_not_generic"][0]
    assert subject_check.passed is False
