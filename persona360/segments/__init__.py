"""Persona360 segment definitions."""

from segments.geographic import GeographicSegment
from segments.demographics import DemographicsSegment
from segments.engagement import EngagementSegment
from segments.interest import InterestSegment
from segments.lifecycle import LifecycleSegment
from segments.rfm import RFMSegment
from segments.cohort import CohortSegment
from segments.channel import ChannelSegment
from segments.campaign import CampaignSegment
from segments.onboarding import OnboardingSegment

SEGMENT_REGISTRY = [
    GeographicSegment(),
    DemographicsSegment(),
    EngagementSegment(),
    InterestSegment(),
    LifecycleSegment(),
    RFMSegment(),
    CohortSegment(),
    ChannelSegment(),
    CampaignSegment(),
    OnboardingSegment(),
]

SEGMENT_MAP = {s.slug: s for s in SEGMENT_REGISTRY}
