"""Segmentation blueprint for Persona360."""

import io
import json

import pandas as pd
from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import current_user

from segments import SEGMENT_REGISTRY, SEGMENT_MAP
from data_layer import load_contacts_base
import predictive_models
import db as appdb

seg_bp = Blueprint("seg", __name__, url_prefix="/seg", template_folder="../templates/seg")


@seg_bp.route("/")
def index():
    return render_template("seg/index.html")


@seg_bp.route("/api/segments")
def api_segments():
    """List all available segments."""
    result = []
    for s in SEGMENT_REGISTRY:
        result.append({
            "number": s.number,
            "name": s.name,
            "slug": s.slug,
            "description": s.description,
            "chart_type": s.chart_type,
            "documentation": s.documentation,
            "scatter_axes": s.scatter_axes,
        })
    return jsonify(result)


@seg_bp.route("/api/segment/<slug>")
def api_segment(slug):
    """Run a segment and return classified data."""
    seg = SEGMENT_MAP.get(slug)
    if not seg:
        return jsonify({"error": "Segment not found"}), 404

    force = request.args.get("force", "0") == "1"
    df = seg.run(force_refresh=force)

    # Distribution
    dist = df["segment_label"].value_counts().to_dict()

    # Summary stats per label
    summary = []
    for label, group in df.groupby("segment_label"):
        summary.append({
            "label": label,
            "count": len(group),
            "pct": round(len(group) / len(df) * 100, 1),
            "avg_events": round(group["event_count"].mean(), 1) if "event_count" in group else 0,
            "avg_spent": round(group["total_spent"].mean(), 2) if "total_spent" in group else 0,
        })

    summary.sort(key=lambda x: x["count"], reverse=True)

    appdb.log_activity(
        current_user.id, current_user.username,
        "segment_run", f"Ran segment: {seg.name}"
    )

    return jsonify({
        "slug": slug,
        "name": seg.name,
        "chart_type": seg.chart_type,
        "total_users": len(df),
        "distribution": dist,
        "summary": summary,
        "scatter_axes": seg.scatter_axes,
    })


@seg_bp.route("/api/scatter/<slug>")
def api_scatter(slug):
    """Return scatter plot data for a segment."""
    seg = SEGMENT_MAP.get(slug)
    if not seg:
        return jsonify({"error": "Segment not found"}), 404

    axes = seg.scatter_axes
    if not axes:
        return jsonify({"error": "No scatter axes defined"}), 400

    df = seg.run()

    x_col = axes.get("x", "event_count")
    y_col = axes.get("y", "active_days")
    color_col = axes.get("color", "segment_label")

    # Sample for performance (max 2000 points)
    if len(df) > 2000:
        df = df.sample(2000, random_state=42)

    # Build data points
    points = []
    for _, row in df.iterrows():
        x_val = row.get(x_col, 0)
        y_val = row.get(y_col, 0)
        c_val = row.get(color_col, "Unknown")
        # Convert to native Python types
        try:
            x_val = float(x_val) if not isinstance(x_val, str) else x_val
        except (ValueError, TypeError):
            x_val = str(x_val)
        try:
            y_val = float(y_val) if not isinstance(y_val, str) else y_val
        except (ValueError, TypeError):
            y_val = str(y_val)

        points.append({"x": x_val, "y": y_val, "label": str(c_val)})

    return jsonify({
        "x_axis": x_col,
        "y_axis": y_col,
        "color_by": color_col,
        "points": points,
    })


@seg_bp.route("/api/pipeline", methods=["POST"])
def api_pipeline():
    """Progressive filter pipeline. POST a chain of filters, return funnel counts."""
    data = request.get_json()
    if not data or "filters" not in data:
        return jsonify({"error": "Missing filters"}), 400

    filters = data["filters"]  # list of {"slug": "...", "labels": ["..."]}

    # Start with all users
    df = load_contacts_base()
    total = len(df)
    funnel = [{"step": "All Users", "count": total}]

    current_ids = set(df["user_id"].tolist())

    for filt in filters:
        slug = filt.get("slug")
        labels = filt.get("labels", [])

        seg = SEGMENT_MAP.get(slug)
        if not seg:
            continue

        seg_df = seg.run()
        # Filter to matching labels
        if labels:
            matching = seg_df[seg_df["segment_label"].isin(labels)]
        else:
            matching = seg_df

        matching_ids = set(matching["user_id"].tolist())
        current_ids = current_ids & matching_ids

        funnel.append({
            "step": f"{seg.name}: {', '.join(labels) if labels else 'All'}",
            "count": len(current_ids),
        })

    # Get filtered user details
    filtered_df = df[df["user_id"].isin(current_ids)]
    sample = filtered_df.head(100)

    users_preview = []
    for _, row in sample.iterrows():
        users_preview.append({
            "user_id": int(row["user_id"]),
            "full_name": str(row.get("full_name", "")),
            "email": str(row.get("email", "")),
            "region": str(row.get("region", "")),
            "user_type": str(row.get("user_type", "")),
            "event_count": int(row.get("event_count", 0)),
            "total_spent": float(row.get("total_spent", 0)),
        })

    return jsonify({
        "funnel": funnel,
        "filtered_count": len(current_ids),
        "users_preview": users_preview,
    })


@seg_bp.route("/api/export", methods=["POST"])
def api_export():
    """Export filtered users as CSV or Excel."""
    data = request.get_json()
    filters = data.get("filters", [])
    fmt = data.get("format", "csv")

    df = load_contacts_base()
    current_ids = set(df["user_id"].tolist())

    for filt in filters:
        slug = filt.get("slug")
        labels = filt.get("labels", [])
        seg = SEGMENT_MAP.get(slug)
        if not seg:
            continue
        seg_df = seg.run()
        if labels:
            matching = seg_df[seg_df["segment_label"].isin(labels)]
        else:
            matching = seg_df
        current_ids = current_ids & set(matching["user_id"].tolist())

    filtered = df[df["user_id"].isin(current_ids)]

    export_cols = [
        "user_id", "full_name", "email", "age", "gender", "city", "state",
        "region", "user_type", "account_status", "event_count", "active_days",
        "order_count", "total_spent",
    ]
    available = [c for c in export_cols if c in filtered.columns]
    export_df = filtered[available]

    buf = io.BytesIO()
    if fmt == "excel":
        export_df.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         as_attachment=True, download_name="persona360_export.xlsx")
    else:
        export_df.to_csv(buf, index=False)
        buf.seek(0)
        return send_file(buf, mimetype="text/csv", as_attachment=True,
                         download_name="persona360_export.csv")


@seg_bp.route("/api/predict/<model>")
def api_predict(model):
    """Run a predictive model."""
    df = load_contacts_base()

    if model == "churn":
        result, fi = predictive_models.predict_churn(df)
        # Summary
        dist = result["churn_risk"].value_counts().to_dict()
        top = result.head(20).to_dict(orient="records")
        return jsonify({
            "model": "churn",
            "distribution": {str(k): v for k, v in dist.items()},
            "top_users": top,
            "feature_importances": fi,
        })
    elif model == "ltv":
        result, fi = predictive_models.predict_ltv(df)
        dist = result["ltv_tier"].value_counts().to_dict()
        top = result.head(20).to_dict(orient="records")
        return jsonify({
            "model": "ltv",
            "distribution": {str(k): v for k, v in dist.items()},
            "top_users": top,
            "feature_importances": fi,
        })
    elif model == "interest":
        result, fi = predictive_models.predict_interest(df)
        # Top category distribution
        dist = result["top_predicted_category"].value_counts().to_dict()
        top = result.head(20).to_dict(orient="records")
        return jsonify({
            "model": "interest",
            "distribution": dist,
            "top_users": top,
            "feature_importances": fi,
        })
    else:
        return jsonify({"error": "Unknown model"}), 404


@seg_bp.route("/api/deployed")
def api_deployed():
    """List deployed segments."""
    rows = appdb.get_deployed_segments()
    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "name": r["name"],
            "username": r["username"],
            "definition": r["definition"],
            "description": r["description"],
            "created_at": r["created_at"],
        })
    return jsonify(result)


@seg_bp.route("/api/deploy", methods=["POST"])
def api_deploy():
    """Deploy a segment configuration."""
    data = request.get_json()
    name = data.get("name", "Untitled")
    definition = json.dumps(data.get("filters", []))
    description = data.get("description", "")

    appdb.deploy_segment(
        current_user.id, current_user.username,
        name, definition, description,
    )
    appdb.log_activity(
        current_user.id, current_user.username,
        "deploy_segment", f"Deployed: {name}",
    )
    return jsonify({"status": "ok", "message": f"Segment '{name}' deployed."})
