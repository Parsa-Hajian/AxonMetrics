"""Onboarding completion segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class OnboardingSegment(BaseSegment):
    number = 10
    name = "Onboarding"
    slug = "onboarding"
    description = "Classify users by onboarding completion level."
    chart_type = "bar"

    LABELS = ["Complete", "Almost", "Partial", "Minimal"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        def _label(row):
            ev = bool(row["email_verified"])
            pc = bool(row["profile_completed"])
            av = bool(row["account_verified"])

            if ev and pc and av:
                return "Complete"
            if ev and pc:
                return "Almost"
            if ev:
                return "Partial"
            return "Minimal"

        df["segment_label"] = df.apply(_label, axis=1)
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Onboarding Completion Segmentation",
            "description": "Classifies users by how much of the onboarding process they have completed.",
            "methodology": (
                "Complete: email verified + profile completed + account verified. "
                "Almost: email verified + profile completed, not verified. "
                "Partial: email verified only. "
                "Minimal: registered only, nothing verified."
            ),
            "labels": self.LABELS,
        }
