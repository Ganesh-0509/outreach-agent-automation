"""Tests for Pydantic models."""

from src.models.prospect import Prospect
from src.models.message import MessageDraft
from src.models.state import OutreachState
from src.models.research import ResearchResult, FounderInfo, RecentSignal


def test_prospect_creation():
    p = Prospect(company_name="Razorpay", company_url="https://razorpay.com")
    assert p.company_name == "Razorpay"
    assert p.contact_name is None


def test_message_draft_word_counts():
    draft = MessageDraft(
        linkedin_dm="Hey, noticed you're building something interesting with FastAPI. I've been working on a similar problem with CampusSync — would love to hear how you're handling the async pipeline. Got 10 minutes?",
        cold_email_subject="FastAPI async pipeline question from CampusSync builder",
        cold_email_body="Hey, saw your recent blog post about scaling FastAPI workers. I've been running into similar issues with CampusSync Edge AI — specifically around cold start latency on Render's free tier. Built a career intelligence platform with React + FastAPI + scikit-learn and the inference layer is where things get interesting. Would love to get your take on how you're handling it. Here's my work: github.com/Ganesh-0509",
        project_used="campusync",
        hook_used="FastAPI async pipeline",
        signal_referenced="blog post about scaling",
    )
    assert draft.dm_word_count > 0
    assert draft.email_word_count > 0
    assert draft.dm_word_count <= 120


def test_outreach_state_creation():
    p = Prospect(company_name="TestCo")
    state = OutreachState(prospect=p)
    assert state.current_stage == "pending"
    assert state.retry_count == 0
    assert state.research is None


def test_research_result_flat_schema():
    r = ResearchResult(
        name="Razorpay",
        location="Bangalore, India",
        tech_stack=["Python", "React", "AWS"],
        core_problem="Digital payments infrastructure for India",
        recent_signals=[
            RecentSignal(type="funding", summary="Raised $375M Series F", date="2025-01"),
        ],
        founders=[FounderInfo(name="Shashank Kumar", background="IIT Roorkee")],
        research_quality="high",
    )
    assert r.name == "Razorpay"
    assert r.best_contact == {"name": "Shashank Kumar", "role": "founder"}
    assert "funding" in r.signal_summary
    assert r.founders_summary == "Shashank Kumar"


def test_research_result_empty_signals():
    r = ResearchResult(name="TestCo", research_quality="low")
    assert r.signal_summary == "none found"
    assert r.founders_summary == "unknown"
    assert r.best_contact is None


def test_research_defensive_parse_string_signals():
    """Test that string signals are handled defensively."""
    raw_signals = ["They recently launched a new API", "Raised funding in 2025"]
    clean_signals = []
    for s in raw_signals:
        if isinstance(s, dict):
            clean_signals.append(RecentSignal(**s))
        elif isinstance(s, str):
            clean_signals.append(RecentSignal(
                type="unknown",
                summary=s,
                date=None,
                source=None,
            ))
    r = ResearchResult(name="TestCo", recent_signals=clean_signals, research_quality="low")
    assert len(r.recent_signals) == 2
    assert r.recent_signals[0].type == "unknown"
    assert r.recent_signals[0].summary == "They recently launched a new API"
