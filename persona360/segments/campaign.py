"""Campaign affinity segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base, query_campaign_data


class CampaignSegment(BaseSegment):
    number = 9
    name = "Campaign Affinity"
    slug = "campaign_affinity"
    description = "Classify users by their campaign interaction patterns."
    chart_type = "bar"

    LABELS = ["Campaign Enthusiast", "Occasional Participant", "Passive Viewer", "Non-Participant"]

    def get_data(self) -> pd.DataFrame:
        users = load_contacts_base()
        camps = query_campaign_data()

        if camps.empty:
            users["camp_total"] = 0
            users["camp_clicks"] = 0
            users["camp_converts"] = 0
            return users

        # Aggregate per user
        totals = camps.groupby("user_id").size().reset_index(name="camp_total")
        clicks = (
            camps[camps["interaction_type"] == "click"]
            .groupby("user_id")
            .size()
            .reset_index(name="camp_clicks")
        )
        converts = (
            camps[camps["interaction_type"] == "convert"]
            .groupby("user_id")
            .size()
            .reset_index(name="camp_converts")
        )

        users = users.merge(totals, on="user_id", how="left")
        users = users.merge(clicks, on="user_id", how="left")
        users = users.merge(converts, on="user_id", how="left")
        users["camp_total"] = users["camp_total"].fillna(0).astype(int)
        users["camp_clicks"] = users["camp_clicks"].fillna(0).astype(int)
        users["camp_converts"] = users["camp_converts"].fillna(0).astype(int)
        return users

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        def _label(row):
            total = row["camp_total"]
            clicks = row["camp_clicks"]
            converts = row["camp_converts"]

            if total == 0:
                return "Non-Participant"
            if converts >= 2 or (clicks >= 3 and total >= 5):
                return "Campaign Enthusiast"
            if clicks >= 1 or total >= 3:
                return "Occasional Participant"
            return "Passive Viewer"

        df["segment_label"] = df.apply(_label, axis=1)
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Campaign Affinity Segmentation",
            "description": "Classifies users by how actively they engage with marketing campaigns.",
            "methodology": (
                "Campaign Enthusiast: 2+ conversions or 3+ clicks with 5+ total interactions. "
                "Occasional Participant: 1+ clicks or 3+ total interactions. "
                "Passive Viewer: has interactions but few clicks. "
                "Non-Participant: no campaign interactions."
            ),
            "labels": self.LABELS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "camp_total", "y": "camp_clicks", "color": "segment_label"}
