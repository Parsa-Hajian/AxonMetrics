"""Registration cohort segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class CohortSegment(BaseSegment):
    number = 7
    name = "Cohort"
    slug = "cohort"
    description = "Group users by their registration month to analyze cohort behavior."
    chart_type = "bar"

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["reg_month"] = pd.to_datetime(df["registration_date"]).dt.to_period("M").astype(str)
        df["segment_label"] = df["reg_month"]
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Cohort Segmentation",
            "description": "Groups users by their registration month to track cohort-level behavior and retention.",
            "methodology": "Registration date is bucketed by calendar month (YYYY-MM). Activity metrics are computed per cohort.",
            "labels": [],
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "days_since_registration", "y": "event_count", "color": "segment_label"}
