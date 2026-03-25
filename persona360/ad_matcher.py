"""Text-based ad-to-segment matching engine for Persona360."""

import re
from collections import defaultdict

CATEGORIES = [
    "Technology", "Fashion", "Food & Dining", "Travel", "Entertainment",
    "Health & Beauty", "Home & Living", "Sports", "Education", "Finance",
]

CATEGORY_KEYWORDS = {
    "Technology": ["tech", "software", "hardware", "computer", "laptop", "phone", "gadget", "device", "app", "digital", "ai", "cloud", "saas", "electronics"],
    "Fashion": ["fashion", "clothing", "apparel", "shoes", "dress", "style", "wear", "outfit", "designer", "brand", "luxury", "accessories", "jewelry"],
    "Food & Dining": ["food", "restaurant", "dining", "meal", "recipe", "cook", "kitchen", "delivery", "grocery", "organic", "snack", "beverage", "coffee"],
    "Travel": ["travel", "trip", "vacation", "flight", "hotel", "booking", "destination", "adventure", "explore", "tourism", "cruise", "resort"],
    "Entertainment": ["entertainment", "movie", "music", "game", "streaming", "concert", "show", "fun", "play", "media", "video", "podcast"],
    "Health & Beauty": ["health", "beauty", "fitness", "wellness", "skincare", "gym", "yoga", "supplement", "vitamin", "organic", "cosmetic", "spa"],
    "Home & Living": ["home", "furniture", "decor", "interior", "garden", "kitchen", "living", "bedroom", "house", "apartment", "renovation", "design"],
    "Sports": ["sports", "athletic", "fitness", "running", "training", "workout", "gear", "outdoor", "cycling", "swimming", "basketball", "football"],
    "Education": ["education", "learning", "course", "training", "skill", "certification", "online", "class", "tutorial", "workshop", "academy", "study"],
    "Finance": ["finance", "banking", "investment", "savings", "credit", "loan", "insurance", "money", "budget", "wealth", "trading", "crypto"],
}

AGE_KEYWORDS = {
    "young": (18, 24),
    "millennial": (25, 40),
    "gen-z": (18, 26),
    "gen z": (18, 26),
    "teen": (18, 19),
    "adult": (25, 54),
    "senior": (55, 65),
    "middle-aged": (35, 54),
    "professional": (25, 54),
    "young adult": (18, 30),
}

ENGAGEMENT_KEYWORDS = {
    "exclusive": "Power User",
    "premium": "Power User",
    "vip": "Power User",
    "loyal": "Active",
    "new": "Casual",
    "discover": "Casual",
    "try": "Casual",
    "come back": "Dormant",
    "miss you": "Dormant",
    "return": "Dormant",
    "win back": "Dormant",
    "reactivate": "Dormant",
}

LIFECYCLE_OBJECTIVE_MAP = {
    "Awareness": ["New", "Onboarding", "Casual"],
    "Engagement": ["Active", "Onboarding", "Potential Loyalist"],
    "Conversion": ["Active", "Loyal", "Power User", "Champions"],
    "Retention": ["At-Risk", "Dormant", "Hibernating", "Churned"],
}


def extract_signals(text: str) -> dict:
    """Extract category, demographic, and behavioral signals from ad text."""
    text_lower = text.lower()
    signals = {
        "categories": defaultdict(float),
        "age_hints": [],
        "gender_hints": [],
        "engagement_hints": [],
        "tone": "neutral",
    }

    # Category signals
    for cat, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if kw in text_lower:
                score += 1
        if score > 0:
            signals["categories"][cat] = score

    # Age signals
    for kw, (lo, hi) in AGE_KEYWORDS.items():
        if kw in text_lower:
            signals["age_hints"].append((lo, hi))

    # Gender signals
    male_words = ["men", "man", "his", "him", "male", "guys", "gentleman"]
    female_words = ["women", "woman", "her", "she", "female", "ladies", "girl"]
    for w in male_words:
        if re.search(r'\b' + w + r'\b', text_lower):
            signals["gender_hints"].append("M")
            break
    for w in female_words:
        if re.search(r'\b' + w + r'\b', text_lower):
            signals["gender_hints"].append("F")
            break

    # Engagement signals
    for kw, level in ENGAGEMENT_KEYWORDS.items():
        if kw in text_lower:
            signals["engagement_hints"].append(level)

    # Tone
    urgent_words = ["limited", "hurry", "last chance", "now", "today only", "flash"]
    premium_words = ["exclusive", "premium", "luxury", "elite", "vip"]
    if any(w in text_lower for w in urgent_words):
        signals["tone"] = "urgent"
    elif any(w in text_lower for w in premium_words):
        signals["tone"] = "premium"

    return signals


def score_category_match(ad_category: str, user_interest: str) -> float:
    """Score 0-100 how well ad category matches user interest."""
    if not ad_category or not user_interest:
        return 30.0
    if ad_category == user_interest:
        return 100.0
    # Partial affinity map
    affinity = {
        ("Technology", "Education"): 60,
        ("Technology", "Finance"): 50,
        ("Fashion", "Health & Beauty"): 65,
        ("Food & Dining", "Health & Beauty"): 45,
        ("Travel", "Entertainment"): 55,
        ("Health & Beauty", "Sports"): 60,
        ("Home & Living", "Fashion"): 40,
        ("Sports", "Health & Beauty"): 55,
        ("Education", "Technology"): 60,
        ("Finance", "Technology"): 50,
        ("Entertainment", "Technology"): 45,
    }
    pair = (ad_category, user_interest)
    reverse = (user_interest, ad_category)
    if pair in affinity:
        return float(affinity[pair])
    if reverse in affinity:
        return float(affinity[reverse])
    return 20.0


def score_demographic_match(target_age: tuple, target_gender: str,
                            user_age_group: str, user_gender: str) -> float:
    """Score demographic alignment 0-100."""
    score = 50.0  # base

    if target_age:
        lo, hi = target_age
        # Map age group to midpoint
        age_mid = {
            "18-24": 21, "25-34": 30, "35-44": 40,
            "45-54": 50, "55-64": 60, "65+": 67,
        }.get(user_age_group, 35)
        if lo <= age_mid <= hi:
            score += 30
        elif abs(age_mid - (lo + hi) / 2) <= 10:
            score += 15

    if target_gender:
        if target_gender == user_gender:
            score += 20
        elif target_gender == "All" or not target_gender:
            score += 10

    return min(100.0, score)


def score_behavioral_match(engagement_level: str, tone: str = "neutral") -> float:
    """Score how receptive this engagement level is to ads."""
    base = {
        "Power User": 85,
        "Active": 75,
        "Casual": 55,
        "Dormant": 35,
        "Never Active": 15,
    }.get(engagement_level, 50)

    if tone == "urgent" and engagement_level in ("Active", "Power User"):
        base += 10
    if tone == "premium" and engagement_level == "Power User":
        base += 10

    return min(100.0, float(base))


def score_lifecycle_match(objective: str, lifecycle_stage: str) -> float:
    """Score lifecycle stage vs campaign objective."""
    good_stages = LIFECYCLE_OBJECTIVE_MAP.get(objective, [])
    if lifecycle_stage in good_stages:
        return 85.0
    # Partial matches
    if objective == "Awareness" and lifecycle_stage in ("Active", "Loyal"):
        return 50.0
    if objective == "Conversion" and lifecycle_stage in ("Casual", "At-Risk"):
        return 45.0
    if objective == "Retention" and lifecycle_stage in ("Loyal", "Active"):
        return 40.0
    return 25.0


def analyze_ad(headline: str, body: str, category: str, objective: str,
               target_age: tuple = None, target_gender: str = None,
               budget_tier: str = None) -> list:
    """
    Analyze ad content and return top 5 matching audience segments.

    Returns list of dicts with: segment_description, composite_score,
    estimated_reach, predicted_engagement, explanation.
    """
    from segments import SEGMENT_REGISTRY, SEGMENT_MAP

    text = f"{headline} {body}"
    signals = extract_signals(text)

    # If no category explicitly set, infer from text
    if not category and signals["categories"]:
        category = max(signals["categories"], key=signals["categories"].get)

    # Determine target age range
    age_range = target_age
    if not age_range and signals["age_hints"]:
        lo = min(h[0] for h in signals["age_hints"])
        hi = max(h[1] for h in signals["age_hints"])
        age_range = (lo, hi)

    gender_target = target_gender
    if not gender_target and signals["gender_hints"]:
        gender_target = signals["gender_hints"][0]

    # Load segment data for key dimensions
    try:
        engagement_seg = SEGMENT_MAP["engagement"].run()
        lifecycle_seg = SEGMENT_MAP["lifecycle"].run()
        interest_seg = SEGMENT_MAP["interest"].run()
        demographics_seg = SEGMENT_MAP["demographics"].run()
    except Exception:
        return []

    # Build user-level data
    users = engagement_seg[["user_id", "segment_label"]].rename(columns={"segment_label": "engagement"})
    users = users.merge(
        lifecycle_seg[["user_id", "segment_label"]].rename(columns={"segment_label": "lifecycle"}),
        on="user_id", how="left"
    )
    users = users.merge(
        interest_seg[["user_id", "segment_label"]].rename(columns={"segment_label": "interest"}),
        on="user_id", how="left"
    )
    users = users.merge(
        demographics_seg[["user_id", "age_group", "gender", "user_type"]],
        on="user_id", how="left"
    )

    # Define candidate segments (combinations of key dimensions)
    # Group users by engagement x lifecycle x interest
    groups = users.groupby(["engagement", "lifecycle", "interest"]).agg(
        user_count=("user_id", "count"),
        top_age_group=("age_group", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "25-34"),
        top_gender=("gender", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "M"),
    ).reset_index()

    # Filter to groups with at least 50 users
    groups = groups[groups["user_count"] >= 50]

    # Score each group
    results = []
    for _, g in groups.iterrows():
        cat_score = score_category_match(category, g["interest"])
        demo_score = score_demographic_match(age_range, gender_target, g["top_age_group"], g["top_gender"])
        behav_score = score_behavioral_match(g["engagement"], signals.get("tone", "neutral"))
        life_score = score_lifecycle_match(objective, g["lifecycle"])

        composite = (cat_score * 0.35 + demo_score * 0.25 + behav_score * 0.25 + life_score * 0.15)

        # Predicted engagement rate based on behavioral score
        eng_rate = round(behav_score * 0.08 / 100 + 0.01, 4)  # 1-9% range

        desc = f"{g['engagement']} users in {g['lifecycle']} stage interested in {g['interest']}"
        explanation_parts = []
        if cat_score >= 60:
            explanation_parts.append(f"Strong category alignment with {g['interest']}")
        if demo_score >= 60:
            explanation_parts.append(f"Good demographic fit ({g['top_age_group']}, {g['top_gender']})")
        if behav_score >= 60:
            explanation_parts.append(f"High engagement receptivity ({g['engagement']})")
        if life_score >= 60:
            explanation_parts.append(f"Lifecycle stage ({g['lifecycle']}) matches {objective} objective")
        if not explanation_parts:
            explanation_parts.append("Moderate overall alignment across dimensions")

        results.append({
            "segment_description": desc,
            "engagement_level": g["engagement"],
            "lifecycle_stage": g["lifecycle"],
            "interest_category": g["interest"],
            "composite_score": round(composite, 1),
            "estimated_reach": int(g["user_count"]),
            "predicted_engagement_rate": eng_rate,
            "explanation": ". ".join(explanation_parts) + ".",
            "scores": {
                "category": round(cat_score, 1),
                "demographic": round(demo_score, 1),
                "behavioral": round(behav_score, 1),
                "lifecycle": round(life_score, 1),
            },
        })

    # Sort by composite score descending, take top 5
    results.sort(key=lambda x: x["composite_score"], reverse=True)
    return results[:5]
