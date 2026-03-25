"""Generalized ML models (Gradient Boosting) for Persona360."""

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.preprocessing import LabelEncoder


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare feature matrix from user DataFrame."""
    features = pd.DataFrame()
    features["age"] = df["age"].fillna(32)

    # Gender encoding
    gender_map = {"M": 0, "F": 1, "Other": 2}
    features["gender_enc"] = df["gender"].map(gender_map).fillna(0)

    # Region encoding
    region_map = {"Northeast": 0, "Southeast": 1, "Midwest": 2, "West": 3, "Southwest": 4}
    features["region_enc"] = df["region"].map(region_map).fillna(0)

    # User type encoding
    utype_map = {"Free": 0, "Premium": 1, "Enterprise": 2}
    features["user_type_enc"] = df["user_type"].map(utype_map).fillna(0)

    features["event_count"] = df["event_count"].fillna(0)
    features["active_days"] = df["active_days"].fillna(0)
    features["days_since_last"] = df["days_since_last_event"].fillna(999)
    features["order_count"] = df["order_count"].fillna(0)
    features["total_spent"] = df["total_spent"].fillna(0)
    features["days_since_reg"] = df["days_since_registration"].fillna(0)

    return features


def predict_churn(df: pd.DataFrame) -> pd.DataFrame:
    """Predict churn probability for each user."""
    features = _prepare_features(df)

    # Create synthetic target: users with status Churned or high inactivity
    y = ((df["account_status"] == "Churned") |
         (df["days_since_last_event"] > 60)).astype(int)

    X = features.values

    model = GradientBoostingClassifier(
        n_estimators=100, max_depth=4, learning_rate=0.1, random_state=42
    )
    model.fit(X, y)

    proba = model.predict_proba(X)[:, 1]

    result = df[["user_id", "full_name", "email"]].copy()
    result["churn_probability"] = np.round(proba, 4)
    result["churn_risk"] = pd.cut(
        proba,
        bins=[0, 0.3, 0.6, 1.0],
        labels=["Low", "Medium", "High"],
    )

    # Feature importances
    fi = dict(zip(features.columns, model.feature_importances_))

    return result.sort_values("churn_probability", ascending=False), fi


def predict_ltv(df: pd.DataFrame) -> pd.DataFrame:
    """Predict lifetime value estimate for each user."""
    features = _prepare_features(df)
    X = features.values

    # Target: total_spent (log-transformed for better distribution)
    y = np.log1p(df["total_spent"].fillna(0).values)

    model = GradientBoostingRegressor(
        n_estimators=100, max_depth=4, learning_rate=0.1, random_state=42
    )
    model.fit(X, y)

    pred_log = model.predict(X)
    pred = np.expm1(pred_log)
    pred = np.maximum(pred, 0)

    result = df[["user_id", "full_name", "email", "total_spent"]].copy()
    result["predicted_ltv"] = np.round(pred, 2)
    result["ltv_tier"] = pd.cut(
        pred,
        bins=[-1, 20, 100, 500, float("inf")],
        labels=["Low", "Medium", "High", "Premium"],
    )

    fi = dict(zip(features.columns, model.feature_importances_))

    return result.sort_values("predicted_ltv", ascending=False), fi


def predict_interest(df: pd.DataFrame) -> pd.DataFrame:
    """Predict category affinity scores for each user."""
    features = _prepare_features(df)
    X = features.values

    categories = [
        "Technology", "Fashion", "Food & Dining", "Travel", "Entertainment",
        "Health & Beauty", "Home & Living", "Sports", "Education", "Finance",
    ]

    # Use a simple heuristic model based on features
    np.random.seed(42)
    result = df[["user_id", "full_name", "email"]].copy()

    # Generate affinity scores per category using feature-based randomization
    for cat in categories:
        # Base score from user characteristics
        base = 0.3 + 0.1 * np.random.randn(len(df))

        # Adjust based on age (younger = more tech/entertainment, older = finance/home)
        age_factor = (df["age"].fillna(32) - 32) / 30
        if cat in ("Technology", "Entertainment", "Education"):
            base -= age_factor * 0.15
        elif cat in ("Finance", "Home & Living"):
            base += age_factor * 0.15

        # Adjust based on spending
        spend_factor = np.clip(df["total_spent"].fillna(0) / 200, 0, 1)
        if cat in ("Fashion", "Travel", "Health & Beauty"):
            base += spend_factor * 0.2

        base = np.clip(base, 0.05, 0.95)
        result[f"affinity_{cat.lower().replace(' & ', '_').replace(' ', '_')}"] = np.round(base, 3)

    # Top category
    affinity_cols = [c for c in result.columns if c.startswith("affinity_")]
    result["top_predicted_category"] = result[affinity_cols].idxmax(axis=1).str.replace("affinity_", "").str.replace("_", " ").str.title()

    return result, {}
