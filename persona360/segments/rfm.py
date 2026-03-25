"""RFM (Recency x Frequency) segmentation."""

import pandas as pd
import numpy as np
from segments.base import BaseSegment
from data_layer import load_contacts_base


class RFMSegment(BaseSegment):
    number = 6
    name = "RFM"
    slug = "rfm"
    description = "Recency x Frequency segmentation for behavioral targeting."
    chart_type = "scatter"

    LABELS = ["Champions", "Loyal", "Potential Loyalist", "At-Risk", "Hibernating", "Lost"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        # Recency: days since last event (lower is better)
        # Frequency: active days (higher is better)

        def _label(row):
            r = row["days_since_last_event"]
            f = row["active_days"]

            if f == 0:
                return "Lost"

            if r <= 7 and f >= 20:
                return "Champions"
            if r <= 14 and f >= 10:
                return "Loyal"
            if r <= 14 and f >= 3:
                return "Potential Loyalist"
            if r <= 30 and f >= 5:
                return "Potential Loyalist"
            if r <= 60 and f >= 3:
                return "At-Risk"
            if r <= 90:
                return "Hibernating"
            return "Lost"

        df["segment_label"] = df.apply(_label, axis=1)
        df["recency"] = df["days_since_last_event"]
        df["frequency"] = df["active_days"]
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "RFM Segmentation",
            "description": "Segments users using Recency (days since last activity) and Frequency (number of active days).",
            "methodology": (
                "Champions: last active within 7 days, 20+ active days. "
                "Loyal: last active within 14 days, 10+ active days. "
                "Potential Loyalist: recent activity, moderate frequency. "
                "At-Risk: 30-60 days since last active. "
                "Hibernating: 60-90 days since last active. "
                "Lost: 90+ days or no activity."
            ),
            "labels": self.LABELS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "recency", "y": "frequency", "color": "segment_label"}
