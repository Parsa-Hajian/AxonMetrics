"""Ad matching blueprint for Persona360."""

from flask import Blueprint, render_template, request, jsonify

from ad_matcher import analyze_ad, CATEGORIES

ad_match_bp = Blueprint("ad_match", __name__, url_prefix="/ad-match",
                        template_folder="../templates/ad_match")


@ad_match_bp.route("/")
def upload():
    return render_template("ad_match/upload.html", categories=CATEGORIES)


@ad_match_bp.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Analyze ad and return matching segments."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    headline = data.get("headline", "")
    body = data.get("body", "")
    category = data.get("category", "")
    objective = data.get("objective", "Awareness")
    target_age_min = data.get("target_age_min")
    target_age_max = data.get("target_age_max")
    target_gender = data.get("target_gender", "")
    budget_tier = data.get("budget_tier", "")

    target_age = None
    if target_age_min and target_age_max:
        try:
            target_age = (int(target_age_min), int(target_age_max))
        except (ValueError, TypeError):
            pass

    results = analyze_ad(
        headline=headline,
        body=body,
        category=category,
        objective=objective,
        target_age=target_age,
        target_gender=target_gender if target_gender else None,
        budget_tier=budget_tier if budget_tier else None,
    )

    return jsonify({
        "ad_summary": {
            "headline": headline,
            "body": body[:200],
            "category": category,
            "objective": objective,
        },
        "matches": results,
    })


@ad_match_bp.route("/api/categories")
def api_categories():
    """List available product categories."""
    return jsonify(CATEGORIES)
