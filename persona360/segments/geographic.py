"""Geographic segmentation by US region."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class GeographicSegment(BaseSegment):
    number = 1
    name = "Geographic"
    slug = "geographic"
    description = "Segment users by US macro-region and state."
    chart_type = "bar"

    REGIONS = ["Northeast", "Southeast", "Midwest", "West", "Southwest"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["segment_label"] = df["region"].fillna("Unknown")
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Geographic Segmentation",
            "description": "Classifies users by their US macro-region based on state of residence.",
            "methodology": "Direct mapping from user state to one of five US macro-regions: Northeast, Southeast, Midwest, West, Southwest.",
            "labels": self.REGIONS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "state", "y": "event_count", "color": "region"}
