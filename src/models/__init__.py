"""Pydantic data models for the outreach agent system."""

from .prospect import Prospect
from .research import FounderInfo, RecentSignal, ResearchResult
from .message import MessageDraft
from .campaign import Campaign, CampaignStatus
from .state import OutreachState

__all__ = [
    "Prospect",
    "FounderInfo",
    "RecentSignal",
    "ResearchResult",
    "MessageDraft",
    "Campaign",
    "CampaignStatus",
    "OutreachState",
]
