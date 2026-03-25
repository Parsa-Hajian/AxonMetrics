"""Interest/category-based segmentation."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base, query_top_categories


CATEGORIES = [
    "Technology", "Fashion", "Food & Dining", "Travel", "Entertainment",
    "Health & Beauty", "Home & Living", "Sports", "Education", "Finance",
]


class InterestSegment(BaseSegment):
    number = 4
    name = "Interest"
    slug = "interest"
    description = "Segment users by their primary product category interest."
    chart_type = "bar"

    def get_data(self) -> pd.DataFrame:
        df = load_contacts_base()
        user_ids = df["user_id"].tolist()
        cats = query_top_categories(user_ids)

        if cats.empty:
            df["top_category"] = "Unknown"
            return df

        # Get top category per user
        top = cats.sort_values("cnt", ascending=False).drop_duplicates("user_id", keep="first")
        top = top[["user_id", "category"]].rename(columns={"category": "top_category"})

        df = df.merge(top, on="user_id", how="left")
        df["top_category"] = df["top_category"].fillna("Unknown")
        return df

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["segment_label"] = df["top_category"]
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Interest Segmentation",
            "description": "Classifies users by their most frequently purchased product category.",
            "methodology": "Counts order frequency per category per user. The category with the highest order count becomes the user's primary interest.",
            "labels": CATEGORIES + ["Unknown"],
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "order_count", "y": "total_spent", "color": "segment_label"}
