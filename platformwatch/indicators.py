"""KPI indicators with statistical status computation for PlatformWatch."""

import datetime
import math
import numpy as np
from scipy import stats as sp_stats

import data_layer

# ---------------------------------------------------------------------------
# Statistical engine
# ---------------------------------------------------------------------------

def compute_status_simple(values, name="indicator"):
    """Compute status using simple z-score approach."""
    if not values or len(values) < 3:
        return {"status": "gray", "message": "Insufficient data", "z_score": 0, "trend": "flat"}

    arr = np.array(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if len(arr) < 3:
        return {"status": "gray", "message": "Insufficient valid data", "z_score": 0, "trend": "flat"}

    recent = arr[-3:]
    historical = arr[:-3] if len(arr) > 6 else arr

    mean = np.mean(historical)
    std = np.std(historical)
    current = np.mean(recent)

    if std < 1e-10:
        z = 0.0
    else:
        z = (current - mean) / std

    # Trend via linear regression
    x = np.arange(len(arr))
    slope, _, r_value, _, _ = sp_stats.linregress(x, arr)
    if abs(r_value) < 0.2:
        trend = "flat"
    elif slope > 0:
        trend = "up"
    else:
        trend = "down"

    if abs(z) < 1.0:
        status = "green"
        message = f"{name} is within normal range"
    elif abs(z) < 2.0:
        status = "yellow"
        direction = "above" if z > 0 else "below"
        message = f"{name} is moderately {direction} normal ({z:+.1f} sigma)"
    else:
        status = "red"
        direction = "above" if z > 0 else "below"
        message = f"{name} is significantly {direction} normal ({z:+.1f} sigma)"

    return {"status": status, "message": message, "z_score": round(z, 2), "trend": trend}


def compute_status_seasonal(values, period=7, name="indicator"):
    """Compute status accounting for weekly seasonality."""
    if not values or len(values) < period * 2:
        return compute_status_simple(values, name)

    arr = np.array(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    n = len(arr)
    if n < period * 2:
        return compute_status_simple(values, name)

    # Remove seasonal component
    seasonal = np.zeros(period)
    for i in range(period):
        indices = list(range(i, n, period))
        seasonal[i] = np.mean(arr[indices])
    seasonal -= np.mean(seasonal)

    deseasonalized = arr.copy()
    for i in range(n):
        deseasonalized[i] -= seasonal[i % period]

    result = compute_status_simple(deseasonalized.tolist(), name)

    # Also compute raw trend
    recent_raw = arr[-3:]
    overall_mean = np.mean(arr)
    result["current_value"] = round(float(np.mean(recent_raw)), 2)
    result["mean"] = round(float(overall_mean), 2)

    return result


# ---------------------------------------------------------------------------
# Indicator definitions
# ---------------------------------------------------------------------------

INDICATORS = [
    # --- Funnel ---
    {
        "id": "new_user_activation",
        "name": "New User Activation",
        "short_desc": "Percentage of new users who complete initial onboarding steps",
        "category": "Funnel",
        "unit": "%",
        "status_fn": "seasonal",
        "info": {
            "what": "Tracks the rate at which newly registered users complete their activation steps, including email verification and initial profile setup.",
            "flow": "User registers -> receives verification email -> verifies email -> completes profile -> activation counted",
            "significance": "A drop in activation rate signals friction in the onboarding flow, potentially caused by email deliverability issues, confusing UI, or broken verification links."
        }
    },
    {
        "id": "email_verification",
        "name": "Email Verification Rate",
        "short_desc": "Percentage of users who verify their email address",
        "category": "Funnel",
        "unit": "%",
        "status_fn": "seasonal",
        "info": {
            "what": "Measures the proportion of registered users who successfully verify their email address.",
            "flow": "User registers -> verification email sent -> user clicks link -> email marked verified",
            "significance": "Low verification rates may indicate spam folder issues, delayed emails, or users registering with invalid addresses. Verified emails are essential for account security and communication."
        }
    },
    {
        "id": "account_verification",
        "name": "Account Verification Rate",
        "short_desc": "Percentage of users who complete full account verification",
        "category": "Funnel",
        "unit": "%",
        "status_fn": "seasonal",
        "info": {
            "what": "Tracks the rate at which users complete full identity verification, which unlocks premium platform features.",
            "flow": "User registers -> verifies email -> submits verification documents -> review -> account verified",
            "significance": "Account verification is a trust signal. Low rates may indicate the process is too cumbersome or users do not understand the benefits of verification."
        }
    },
    {
        "id": "product_clickthrough",
        "name": "Product Click-through",
        "short_desc": "Number of product listing clicks per day",
        "category": "Funnel",
        "unit": "clicks",
        "status_fn": "seasonal",
        "info": {
            "what": "Counts the daily number of clicks on product listings across the platform catalog.",
            "flow": "User browses catalog -> views product listing -> clicks on product -> click recorded",
            "significance": "Product click-through is a leading indicator of purchase intent. A decline suggests catalog relevance issues, poor search results, or UI problems on product listing pages."
        }
    },
    {
        "id": "conversion_rate",
        "name": "Conversion Rate",
        "short_desc": "Number of completed purchases per day",
        "category": "Funnel",
        "unit": "conversions",
        "status_fn": "seasonal",
        "info": {
            "what": "Tracks the daily count of users who complete the checkout process and make a purchase.",
            "flow": "User adds to cart -> enters checkout -> provides payment -> order confirmed -> conversion counted",
            "significance": "The bottom of the purchase funnel. Drops here indicate checkout friction, payment processing issues, pricing concerns, or inventory problems."
        }
    },
    {
        "id": "search_effectiveness",
        "name": "Search Effectiveness",
        "short_desc": "Daily search activity across the platform",
        "category": "Funnel",
        "unit": "searches",
        "status_fn": "seasonal",
        "info": {
            "what": "Measures the total number of search queries and search result interactions per day.",
            "flow": "User types search query -> results displayed -> user clicks result or refines search",
            "significance": "Search is a high-intent action. Changes in search volume can indicate shifts in user demand, catalog gaps, or navigation issues that force users to rely on search."
        }
    },
    {
        "id": "campaign_engagement",
        "name": "Campaign Engagement",
        "short_desc": "Daily views and interactions with marketing campaigns",
        "category": "Funnel",
        "unit": "views",
        "status_fn": "seasonal",
        "info": {
            "what": "Tracks how many users view and interact with marketing campaigns, promotions, and featured content.",
            "flow": "Campaign published -> user views campaign -> user takes action -> engagement recorded",
            "significance": "Measures the effectiveness of marketing efforts. Low engagement may indicate poor targeting, creative fatigue, or irrelevant offers."
        }
    },
    {
        "id": "survey_completion",
        "name": "Profile Completion Rate",
        "short_desc": "Percentage of users who complete their profile information",
        "category": "Funnel",
        "unit": "%",
        "status_fn": "seasonal",
        "info": {
            "what": "Measures the rate at which users fill out their complete profile, including preferences and personal details.",
            "flow": "User registers -> prompted to complete profile -> fills fields -> profile marked complete",
            "significance": "Complete profiles enable better personalization and recommendations. Low completion rates suggest the profile form is too long or the value proposition is unclear."
        }
    },
    # --- Volume ---
    {
        "id": "daily_users",
        "name": "Daily Active Users",
        "short_desc": "Number of unique users active per day",
        "category": "Volume",
        "unit": "users",
        "status_fn": "seasonal",
        "info": {
            "what": "Counts the number of unique users who perform at least one action on the platform each day.",
            "flow": "User logs in or performs action -> counted as active for that day",
            "significance": "The primary measure of platform health. Sustained drops in DAU indicate retention problems, while spikes may correlate with marketing campaigns or seasonal patterns."
        }
    },
    {
        "id": "platform_activity",
        "name": "Platform Activity",
        "short_desc": "Total events generated across the platform per day",
        "category": "Volume",
        "unit": "events",
        "status_fn": "seasonal",
        "info": {
            "what": "Tracks the total number of tracked events (clicks, views, actions) across all users per day.",
            "flow": "Users interact with platform -> events tracked and logged -> daily total aggregated",
            "significance": "Overall activity volume reflects platform engagement depth. Declining activity with stable DAU suggests users are doing less per visit."
        }
    },
    {
        "id": "new_signups",
        "name": "New Signups",
        "short_desc": "Number of new user registrations per day",
        "category": "Volume",
        "unit": "users",
        "status_fn": "seasonal",
        "info": {
            "what": "Counts new user accounts created each day through all acquisition channels.",
            "flow": "Visitor arrives -> clicks register -> fills form -> account created -> signup counted",
            "significance": "Growth rate indicator. Drops may signal issues with landing pages, registration flow, or reduced marketing effectiveness."
        }
    },
    {
        "id": "user_sessions",
        "name": "User Sessions",
        "short_desc": "Number of user sessions per day",
        "category": "Volume",
        "unit": "sessions",
        "status_fn": "seasonal",
        "info": {
            "what": "Counts the total number of browsing sessions initiated by users each day.",
            "flow": "User opens app/site -> session starts -> user interacts -> session ends after inactivity",
            "significance": "Sessions per day combined with DAU shows visit frequency. Multiple sessions per user indicates high engagement."
        }
    },
    # --- Retention ---
    {
        "id": "user_retention",
        "name": "User Retention",
        "short_desc": "Percentage of registered users who are active on a given day",
        "category": "Retention",
        "unit": "%",
        "status_fn": "seasonal",
        "info": {
            "what": "Measures what fraction of all registered users are active on a given day (DAU / total registered).",
            "flow": "Total registered users calculated -> daily active users counted -> ratio computed",
            "significance": "A declining retention rate with growing registrations means new users are not sticking. This is the most critical long-term health metric."
        }
    },
    {
        "id": "engagement_depth",
        "name": "Engagement Depth",
        "short_desc": "Average number of events per active user per day",
        "category": "Retention",
        "unit": "events/user",
        "status_fn": "seasonal",
        "info": {
            "what": "Calculates the mean number of events generated per active user each day.",
            "flow": "Total daily events divided by daily active users",
            "significance": "Deeper engagement correlates with higher lifetime value. A declining depth suggests users are losing interest or encountering blockers."
        }
    },
    {
        "id": "feature_usage",
        "name": "Feature Usage Breadth",
        "short_desc": "Number of distinct features used per day",
        "category": "Retention",
        "unit": "features",
        "status_fn": "seasonal",
        "info": {
            "what": "Counts the number of distinct event types (features) triggered across the platform each day.",
            "flow": "All events for the day collected -> distinct event types counted",
            "significance": "Broad feature usage indicates a healthy product. If only a few features are used, others may be undiscoverable or unnecessary."
        }
    },
    {
        "id": "platform_vitality",
        "name": "Platform Vitality",
        "short_desc": "Ratio of events to sessions (events per session)",
        "category": "Retention",
        "unit": "events/session",
        "status_fn": "seasonal",
        "info": {
            "what": "Calculates the average number of events per session, indicating how productive each visit is.",
            "flow": "Total events divided by total sessions for each day",
            "significance": "Higher vitality means users accomplish more per visit. Low vitality may indicate confused navigation or lack of compelling content."
        }
    },
]

INDICATOR_MAP = {ind["id"]: ind for ind in INDICATORS}


def compute_indicator(indicator_id, days_back=30):
    """Compute an indicator's current status and time series."""
    ind = INDICATOR_MAP.get(indicator_id)
    if not ind:
        return {"error": f"Unknown indicator: {indicator_id}"}

    data = data_layer.query_indicator_data(indicator_id, days_back)
    values = [row["value"] for row in data if row["value"] is not None]

    if ind["status_fn"] == "seasonal":
        status = compute_status_seasonal(values, name=ind["name"])
    else:
        status = compute_status_simple(values, name=ind["name"])

    current_value = values[-1] if values else None

    return {
        "id": indicator_id,
        "name": ind["name"],
        "short_desc": ind["short_desc"],
        "category": ind["category"],
        "unit": ind["unit"],
        "info": ind["info"],
        "current_value": current_value,
        "status": status["status"],
        "message": status["message"],
        "z_score": status.get("z_score", 0),
        "trend": status.get("trend", "flat"),
        "series": data,
    }


# ---------------------------------------------------------------------------
# Investigation causes
# ---------------------------------------------------------------------------

INVESTIGATION_CAUSES = {
    "new_user_activation": [
        {"id": "onboarding_ux", "label": "Onboarding UX friction", "desc": "Users dropping off during the activation wizard steps."},
        {"id": "email_delay", "label": "Email delivery delays", "desc": "Verification emails arriving late or going to spam."},
        {"id": "mobile_compat", "label": "Mobile compatibility issues", "desc": "Activation flow broken or awkward on mobile devices."},
    ],
    "email_verification": [
        {"id": "spam_filter", "label": "Spam filter blocking", "desc": "Verification emails caught by spam filters."},
        {"id": "invalid_emails", "label": "Invalid email addresses", "desc": "Users signing up with throwaway or mistyped emails."},
        {"id": "link_expiry", "label": "Verification link expiry", "desc": "Links expiring before users click them."},
    ],
    "account_verification": [
        {"id": "doc_requirements", "label": "Document requirements too strict", "desc": "Users unable to provide required verification documents."},
        {"id": "review_backlog", "label": "Manual review backlog", "desc": "Verification queue growing faster than review capacity."},
        {"id": "unclear_benefits", "label": "Unclear verification benefits", "desc": "Users do not understand why verification is needed."},
    ],
    "product_clickthrough": [
        {"id": "catalog_relevance", "label": "Catalog relevance decline", "desc": "Product listings not matching user interests."},
        {"id": "listing_quality", "label": "Listing quality issues", "desc": "Poor images, descriptions, or pricing display."},
        {"id": "search_ranking", "label": "Search ranking problems", "desc": "Best products not surfacing in results."},
    ],
    "conversion_rate": [
        {"id": "checkout_friction", "label": "Checkout friction", "desc": "Too many steps or confusing checkout flow."},
        {"id": "payment_failures", "label": "Payment processing failures", "desc": "Payment gateway errors or limited payment options."},
        {"id": "pricing_issues", "label": "Pricing or availability issues", "desc": "Products out of stock or prices higher than expected."},
    ],
    "search_effectiveness": [
        {"id": "no_results", "label": "High no-results rate", "desc": "Users searching for items not in catalog."},
        {"id": "poor_ranking", "label": "Poor result ranking", "desc": "Relevant products buried in search results."},
        {"id": "autocomplete", "label": "Autocomplete not helping", "desc": "Search suggestions not guiding users effectively."},
    ],
    "campaign_engagement": [
        {"id": "targeting", "label": "Poor campaign targeting", "desc": "Campaigns shown to uninterested audience segments."},
        {"id": "creative_fatigue", "label": "Creative fatigue", "desc": "Users ignoring repetitive campaign content."},
        {"id": "timing", "label": "Suboptimal timing", "desc": "Campaigns running at low-engagement hours."},
    ],
    "survey_completion": [
        {"id": "form_length", "label": "Form too long", "desc": "Too many fields causing users to abandon."},
        {"id": "value_unclear", "label": "Value proposition unclear", "desc": "Users do not see benefit of completing their profile."},
        {"id": "mobile_form", "label": "Mobile form UX", "desc": "Profile form difficult to complete on mobile devices."},
    ],
    "daily_users": [
        {"id": "acquisition_drop", "label": "Acquisition channel decline", "desc": "Fewer new users arriving from key channels."},
        {"id": "churn_spike", "label": "Churn spike", "desc": "Existing users leaving faster than usual."},
        {"id": "seasonal", "label": "Seasonal pattern", "desc": "Normal cyclical variation in user activity."},
    ],
    "platform_activity": [
        {"id": "feature_outage", "label": "Feature outage", "desc": "Key features unavailable reducing overall activity."},
        {"id": "performance", "label": "Performance degradation", "desc": "Slow page loads causing users to disengage."},
        {"id": "content_stale", "label": "Stale content", "desc": "No new products or content driving exploration."},
    ],
    "new_signups": [
        {"id": "landing_page", "label": "Landing page issues", "desc": "Registration page conversion rate dropped."},
        {"id": "ad_spend", "label": "Ad spend changes", "desc": "Reduced marketing budget affecting inflow."},
        {"id": "competitor", "label": "Competitor activity", "desc": "New competitor capturing potential signups."},
    ],
    "user_sessions": [
        {"id": "push_notifications", "label": "Push notification changes", "desc": "Fewer or less effective notifications driving return visits."},
        {"id": "app_crashes", "label": "App stability issues", "desc": "Crashes preventing session completion."},
        {"id": "login_issues", "label": "Login/auth problems", "desc": "Users unable to start sessions due to auth errors."},
    ],
    "user_retention": [
        {"id": "first_week", "label": "First-week drop-off", "desc": "New users not returning after first visit."},
        {"id": "feature_gap", "label": "Feature gap", "desc": "Users leaving for platforms with better features."},
        {"id": "communication", "label": "Poor re-engagement", "desc": "Lack of effective email/push campaigns to bring users back."},
    ],
    "engagement_depth": [
        {"id": "content_quality", "label": "Content quality decline", "desc": "Less interesting content causing shorter visits."},
        {"id": "ui_confusion", "label": "UI navigation confusion", "desc": "Users unable to find features they want."},
        {"id": "load_times", "label": "Page load times", "desc": "Slow loading reducing pages per visit."},
    ],
    "feature_usage": [
        {"id": "discoverability", "label": "Feature discoverability", "desc": "New features not visible enough to users."},
        {"id": "complexity", "label": "Feature complexity", "desc": "Features too complex for average users."},
        {"id": "onboarding_gaps", "label": "Onboarding gaps", "desc": "New users not introduced to all available features."},
    ],
    "platform_vitality": [
        {"id": "session_quality", "label": "Session quality decline", "desc": "Users starting sessions but not engaging."},
        {"id": "bot_traffic", "label": "Bot traffic inflation", "desc": "Automated sessions inflating count without real engagement."},
        {"id": "quick_bounces", "label": "Quick bounce rate", "desc": "Many sessions ending after a single action."},
    ],
}


def run_investigation(indicator_id, days_back=30):
    """Run investigation for an indicator, returning possible causes with data."""
    causes = INVESTIGATION_CAUSES.get(indicator_id, [])
    if not causes:
        return {"indicator_id": indicator_id, "causes": []}

    indicator_data = compute_indicator(indicator_id, days_back)

    result_causes = []
    for cause in causes:
        severity = "low"
        if indicator_data["status"] == "red":
            severity = "high" if cause == causes[0] else "medium"
        elif indicator_data["status"] == "yellow":
            severity = "medium" if cause == causes[0] else "low"

        result_causes.append({
            "id": cause["id"],
            "label": cause["label"],
            "desc": cause["desc"],
            "severity": severity,
        })

    return {
        "indicator_id": indicator_id,
        "indicator_status": indicator_data["status"],
        "causes": result_causes,
    }


def run_deep_analysis(indicator_id, cause_id, days_back=30):
    """Run deep analysis for a specific cause of an indicator issue."""
    causes = INVESTIGATION_CAUSES.get(indicator_id, [])
    cause = next((c for c in causes if c["id"] == cause_id), None)
    if not cause:
        return {"error": "Cause not found"}

    indicator_data = compute_indicator(indicator_id, days_back)
    event_stats = data_layer.query_event_stats(days_back)

    # Build analysis summary
    analysis = {
        "indicator_id": indicator_id,
        "cause_id": cause_id,
        "cause_label": cause["label"],
        "cause_desc": cause["desc"],
        "indicator_status": indicator_data["status"],
        "indicator_trend": indicator_data["trend"],
        "z_score": indicator_data["z_score"],
        "current_value": indicator_data["current_value"],
        "recommendation": f"Investigate {cause['label'].lower()} by reviewing recent changes "
                          f"to the affected area. Current status is {indicator_data['status']} "
                          f"with a z-score of {indicator_data['z_score']:+.1f}.",
        "related_events": event_stats[:5],
    }
    return analysis


def compute_daily_metrics(date_str):
    """Get hourly metrics for a specific date."""
    return data_layer.query_daily_metrics(date_str)
