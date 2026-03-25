"""User journey monitor blueprint."""

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

import data_layer

monitor_bp = Blueprint("monitor", __name__, template_folder="../templates/monitor", url_prefix="/monitor")

EVENT_LABELS = {
    "page_view": "Page View",
    "product_click": "Product Click",
    "product_detail_view": "Product Detail",
    "product_favorite": "Add to Wishlist",
    "product_share": "Share Product",
    "search_typed": "Search",
    "search_result_click": "Search Result Click",
    "checkout_start": "Checkout Start",
    "checkout_complete": "Purchase",
    "campaign_view": "Campaign View",
    "campaign_action": "Campaign Action",
    "campaign_complete": "Campaign Complete",
    "profile_view": "Profile View",
    "profile_update": "Profile Update",
    "login": "Login",
    "logout": "Logout",
    "notification_click": "Notification Click",
    "registration": "Registration",
}

FUNNELS = {
    "onboarding": {
        "name": "Onboarding Funnel",
        "desc": "New user activation journey",
        "steps": ["registration", "profile_view", "profile_update", "login"],
    },
    "product_discovery": {
        "name": "Product Discovery",
        "desc": "From browsing to purchase",
        "steps": ["page_view", "search_typed", "product_click", "checkout_complete"],
    },
    "engagement_loop": {
        "name": "Engagement Loop",
        "desc": "Core engagement cycle",
        "steps": ["login", "page_view", "product_click", "product_favorite"],
    },
    "campaign_pipeline": {
        "name": "Campaign Pipeline",
        "desc": "Marketing campaign effectiveness",
        "steps": ["campaign_view", "campaign_action", "campaign_complete"],
    },
    "sharing_funnel": {
        "name": "Sharing Funnel",
        "desc": "Product sharing journey",
        "steps": ["product_click", "product_detail_view", "product_share"],
    },
}


def _label(event_name):
    return EVENT_LABELS.get(event_name, event_name)


@monitor_bp.route("/")
@login_required
def user_monitor():
    return render_template("monitor/user_monitor.html")


@monitor_bp.route("/api/journey-tree")
@login_required
def api_journey_tree():
    """Get hierarchical journey tree."""
    days = request.args.get("days", 30, type=int)
    depth = request.args.get("depth", 4, type=int)
    min_users = request.args.get("min_users", 10, type=int)
    tree = data_layer.query_journey_tree(days, depth, min_users)

    def label_tree(nodes):
        for node in nodes:
            node["label"] = _label(node["name"])
            if node.get("children"):
                label_tree(node["children"])
        return nodes

    return jsonify(label_tree(tree))


@monitor_bp.route("/api/funnel/<funnel_id>")
@login_required
def api_funnel(funnel_id):
    """Compute a predefined funnel."""
    funnel = FUNNELS.get(funnel_id)
    if not funnel:
        return jsonify({"error": "Unknown funnel"}), 404

    days = request.args.get("days", 30, type=int)
    result = data_layer.query_funnel(funnel["steps"], days)

    # Add labels
    for step in result:
        step["label"] = _label(step["step"])

    return jsonify({
        "id": funnel_id,
        "name": funnel["name"],
        "desc": funnel["desc"],
        "steps": result,
    })


@monitor_bp.route("/api/event-stats")
@login_required
def api_event_stats():
    """Get event distribution."""
    days = request.args.get("days", 30, type=int)
    stats = data_layer.query_event_stats(days)
    for s in stats:
        s["label"] = _label(s["event_name"])
    return jsonify(stats)


@monitor_bp.route("/api/user-journey/<uid>")
@login_required
def api_user_journey(uid):
    """Get a specific user's journey."""
    days = request.args.get("days", 90, type=int)
    result = data_layer.query_user_journey(uid, days)
    for e in result.get("events", []):
        e["label"] = _label(e["event_name"])
    return jsonify(result)


@monitor_bp.route("/api/top-journeys")
@login_required
def api_top_journeys():
    """Get most common journey paths."""
    days = request.args.get("days", 30, type=int)
    result = data_layer.query_top_journeys(days)

    for r in result:
        labeled_path = " -> ".join([_label(s.strip()) for s in r["path"].split(" -> ")])
        r["labeled_path"] = labeled_path
    return jsonify(result)


@monitor_bp.route("/api/suspicious")
@login_required
def api_suspicious():
    """Get suspicious activity patterns."""
    days = request.args.get("days", 30, type=int)
    return jsonify(data_layer.query_suspicious(days))


@monitor_bp.route("/api/discover-people")
@login_required
def api_discover_people():
    """Get demographics breakdown."""
    event_name = request.args.get("event")
    days = request.args.get("days", 30, type=int)
    result = data_layer.query_demographics(event_name, days)
    return jsonify(result)


@monitor_bp.route("/api/funnels")
@login_required
def api_funnels():
    """List available funnels."""
    result = []
    for fid, f in FUNNELS.items():
        result.append({
            "id": fid,
            "name": f["name"],
            "desc": f["desc"],
            "steps": [_label(s) for s in f["steps"]],
        })
    return jsonify(result)
