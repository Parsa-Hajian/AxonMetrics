"""Lifecycle stage segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class LifecycleSegment(BaseSegment):
    number = 5
    name = "Lifecycle"
    slug = "lifecycle"
    description = "Classify users by their lifecycle stage from new to churned."
    chart_type = "bar"

    LABELS = ["New", "Onboarding", "Active", "Loyal", "At-Risk", "Dormant", "Churned"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        def _stage(row):
            days_reg = row["days_since_registration"]
            ec = row["event_count"]
            ad = row["active_days"]
            dsl = row["days_since_last_event"]

            # Churned: no activity 60+ days
            if ec > 0 and dsl >= 60:
                return "Churned"

            # Dormant: no activity 30+ days
            if ec > 0 and dsl >= 30:
                return "Dormant"

            # New: registered < 7 days ago
            if days_reg < 7:
                return "New"

            # Onboarding: 7-30 days, < 5 events
            if days_reg <= 30 and ec < 5:
                return "Onboarding"

            # At-Risk: declining activity (active days < 20% of days since reg, and reg > 30 days)
            if days_reg > 30 and ad > 0:
                activity_rate = ad / days_reg
                if activity_rate < 0.05 and dsl > 14:
                    return "At-Risk"

            # Loyal: 60+ days since registration, consistent activity
            if days_reg >= 60 and ad >= 10:
                return "Loyal"

            # Active: regular activity
            if ec >= 5:
                return "Active"

            # Never active users
            if ec == 0:
                if days_reg < 7:
                    return "New"
                elif days_reg <= 30:
                    return "Onboarding"
                else:
                    return "Dormant"

            return "Onboarding"

        df["segment_label"] = df.apply(_stage, axis=1)
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Lifecycle Segmentation",
            "description": "Maps each user to a lifecycle stage based on registration age and activity patterns.",
            "methodology": (
                "New: registered < 7 days. "
                "Onboarding: 7-30 days, < 5 events. "
                "Active: regular activity (5+ events). "
                "Loyal: 60+ days, 10+ active days. "
                "At-Risk: low activity rate, last active 14+ days ago. "
                "Dormant: no activity 30+ days. "
                "Churned: no activity 60+ days."
            ),
            "labels": self.LABELS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "days_since_registration", "y": "event_count", "color": "segment_label"}
