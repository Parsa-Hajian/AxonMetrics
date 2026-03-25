"""Engagement level segmentation based on activity."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class EngagementSegment(BaseSegment):
    number = 3
    name = "Engagement"
    slug = "engagement"
    description = "Classify users by their engagement level based on event activity."
    chart_type = "bar"

    LABELS = ["Power User", "Active", "Casual", "Dormant", "Never Active"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        def _label(row):
            ec = row["event_count"]
            ad = row["active_days"]
            dsl = row["days_since_last_event"]

            if ec == 0:
                return "Never Active"
            if ec >= 100 and ad >= 20:
                return "Power User"
            if ec >= 30 and ad >= 10:
                return "Active"
            if ec >= 5 and ad >= 3:
                return "Casual"
            if dsl >= 30:
                return "Dormant"
            return "Casual"

        df["segment_label"] = df.apply(_label, axis=1)
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Engagement Segmentation",
            "description": "Classifies users into engagement tiers based on event volume and recency.",
            "methodology": (
                "Power User: 100+ events, 20+ active days. "
                "Active: 30+ events, 10+ active days. "
                "Casual: 5+ events, 3+ active days. "
                "Dormant: 1+ events, last active 30+ days ago. "
                "Never Active: 0 events."
            ),
            "labels": self.LABELS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "event_count", "y": "active_days", "color": "segment_label"}
