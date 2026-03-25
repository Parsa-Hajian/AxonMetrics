"""Demographics segmentation: age, gender, user type."""

import pandas as pd
from segments.base import BaseSegment
from data_layer import load_contacts_base


class DemographicsSegment(BaseSegment):
    number = 2
    name = "Demographics"
    slug = "demographics"
    description = "Segment users by age group, gender, and account type."
    chart_type = "bar"

    AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]

    def get_data(self) -> pd.DataFrame:
        return load_contacts_base()

    @staticmethod
    def _age_group(age):
        if age < 25:
            return "18-24"
        elif age < 35:
            return "25-34"
        elif age < 45:
            return "35-44"
        elif age < 55:
            return "45-54"
        elif age < 65:
            return "55-64"
        else:
            return "65+"

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["age_group"] = df["age"].apply(self._age_group)
        # Combined label
        df["segment_label"] = df["gender"].fillna("Unknown") + " / " + df["age_group"] + " / " + df["user_type"].fillna("Free")
        return df

    @property
    def documentation(self) -> dict:
        return {
            "title": "Demographics Segmentation",
            "description": "Multi-dimensional demographic classification by gender, age group, and user type.",
            "methodology": "Age bucketed into standard groups. Combined with gender (M/F/Other) and user type (Free/Premium/Enterprise).",
            "labels": self.AGE_GROUPS,
        }

    @property
    def scatter_axes(self) -> dict:
        return {"x": "age", "y": "total_spent", "color": "gender"}
