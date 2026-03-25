"""Preferred marketing channel segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base, query_campaign_data


class ChannelSegment(BaseSegment):
    number = 8
    name = "Channel"
    slug = "channel"
    description = "Segment users by their preferred marketing channel."
    chart_type = "bar"

    LABELS = ["Email", "Push", "Social", "Display", "Direct"]

    def get_data(self) -> pd.DataFrame:
        users = load_contacts_base()
        camps = query_campaign_data()

        if camps.empty:
            users["preferred_channel"] = "Direct"
            return users

        # Count interactions per user per channel
        channel_counts = (
            camps.groupby(["user_id", "campaign_type"])
            .size()
            .reset_index(name="count")
        )

        # Get top channel per user
        top = (
            channel_counts.sort_values("count", ascending=False)
            .drop_duplicates("user_id", keep="first")[["user_id", "campaign_type"]]
            .rename(columns={"campaign_type": "preferred_channel"})
        )

        # Map channel type to label
        channel_map = {"email": "Email", "push": "Push", "social": "Social", "display": "Display"}
        top["preferred_channel"] = top["preferred_channel"].map(channel_map).fillna("Direct")

        users = users.merge(top, on="user_id", how="left")
        users["preferred_channel"] = users["preferred_channel"].fillna("Direct")
        return users

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["segment_label"] = df["preferred_channel"]
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Channel Preference Segmentation",
            "description": "Identifies each user's preferred marketing channel based on campaign interaction data.",
            "methodology": "Counts campaign interactions per channel type per user. The channel with the most interactions is the preferred channel. Users with no campaign data default to 'Direct'.",
            "labels": self.LABELS,
        }
