"""Health dashboard blueprint."""

import datetime
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

import indicators
from indicators import INDICATORS, INDICATOR_MAP, compute_indicator, run_investigation, run_deep_analysis, compute_daily_metrics

health_bp = Blueprint("health", __name__, template_folder="../templates/health", url_prefix="/health")


@health_bp.route("/")
@login_required
def dashboard():
    return render_template("health/dashboard.html")


@health_bp.route("/api/indicators")
@login_required
def api_indicators():
    """List all indicator definitions."""
    result = []
    for ind in INDICATORS:
        result.append({
            "id": ind["id"],
            "name": ind["name"],
            "short_desc": ind["short_desc"],
            "category": ind["category"],
            "unit": ind["unit"],
        })
    return jsonify(result)


@health_bp.route("/api/indicator/<indicator_id>")
@login_required
def api_indicator(indicator_id):
    """Compute a single indicator."""
    days = request.args.get("days", 30, type=int)
    result = compute_indicator(indicator_id, days)
    return jsonify(result)


@health_bp.route("/api/daily")
@login_required
def api_daily():
    """Get hourly metrics for a date."""
    date_str = request.args.get("date", datetime.date.today().isoformat())
    result = compute_daily_metrics(date_str)
    return jsonify(result)


@health_bp.route("/api/refresh/<indicator_id>")
@login_required
def api_refresh(indicator_id):
    """Force refresh an indicator (recompute)."""
    days = request.args.get("days", 30, type=int)
    result = compute_indicator(indicator_id, days)
    return jsonify(result)


@health_bp.route("/api/refresh-all")
@login_required
def api_refresh_all():
    """Refresh all indicators."""
    days = request.args.get("days", 30, type=int)
    results = []
    for ind in INDICATORS:
        results.append(compute_indicator(ind["id"], days))
    return jsonify(results)


@health_bp.route("/api/investigate/<indicator_id>")
@login_required
def api_investigate(indicator_id):
    """Run investigation for an indicator."""
    days = request.args.get("days", 30, type=int)
    result = run_investigation(indicator_id, days)
    return jsonify(result)


@health_bp.route("/api/deep-analysis/<indicator_id>/<cause_id>")
@login_required
def api_deep_analysis(indicator_id, cause_id):
    """Run deep analysis for a specific cause."""
    days = request.args.get("days", 30, type=int)
    result = run_deep_analysis(indicator_id, cause_id, days)
    return jsonify(result)


@health_bp.route("/api/generate-report")
@login_required
def api_generate_report():
    """Generate a text health report."""
    days = request.args.get("days", 30, type=int)

    report_lines = [
        f"PlatformWatch Health Report",
        f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Period: Last {days} days",
        "=" * 60,
        "",
    ]

    categories = {}
    for ind in INDICATORS:
        cat = ind["category"]
        if cat not in categories:
            categories[cat] = []
        result = compute_indicator(ind["id"], days)
        categories[cat].append(result)

    status_emoji = {"green": "[OK]", "yellow": "[WARN]", "red": "[ALERT]", "gray": "[N/A]"}

    for cat, inds in categories.items():
        report_lines.append(f"\n--- {cat} Indicators ---\n")
        for r in inds:
            s = status_emoji.get(r["status"], "[?]")
            val = r["current_value"]
            val_str = f"{val}" if val is not None else "N/A"
            report_lines.append(f"  {s} {r['name']}: {val_str} {r.get('unit', '')}")
            report_lines.append(f"      {r['message']}")
            report_lines.append(f"      Trend: {r['trend']}, Z-score: {r['z_score']:+.1f}")
            report_lines.append("")

    # Summary
    all_results = [r for inds in categories.values() for r in inds]
    reds = sum(1 for r in all_results if r["status"] == "red")
    yellows = sum(1 for r in all_results if r["status"] == "yellow")
    greens = sum(1 for r in all_results if r["status"] == "green")

    report_lines.append("=" * 60)
    report_lines.append(f"Summary: {greens} healthy, {yellows} warnings, {reds} alerts")
    if reds > 0:
        report_lines.append("Action required: Review alert indicators immediately.")
    elif yellows > 0:
        report_lines.append("Monitor: Some indicators need attention.")
    else:
        report_lines.append("All systems healthy.")

    report_lines.append(f"\n-- Axon Metrics | PlatformWatch --")

    return jsonify({"report": "\n".join(report_lines)})
