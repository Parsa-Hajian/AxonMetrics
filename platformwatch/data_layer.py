"""SQLite data layer for PlatformWatch demo data."""

import sqlite3
import datetime
from config import DEMO_DB_PATH

_conn_cache = None


def get_demo_db():
    """Get connection to the demo database."""
    global _conn_cache
    if _conn_cache is None:
        _conn_cache = sqlite3.connect(DEMO_DB_PATH, check_same_thread=False)
        _conn_cache.row_factory = sqlite3.Row
        _conn_cache.execute("PRAGMA journal_mode=WAL")
    return _conn_cache


def _date_n_days_ago(days):
    return (datetime.date.today() - datetime.timedelta(days=days)).isoformat()


def query_indicator_data(indicator_id, days_back=30):
    """Return time-series data for a KPI indicator.

    Returns list of dicts with 'date' and 'value' keys.
    """
    db = get_demo_db()
    cutoff = _date_n_days_ago(days_back)

    METRIC_MAP = {
        "daily_users": "daily_active_users",
        "platform_activity": "total_events",
        "new_signups": "new_signups",
        "user_sessions": "sessions_count",
        "product_clickthrough": "product_clicks",
        "conversion_rate": "checkouts",
        "search_effectiveness": "searches",
        "campaign_engagement": "campaign_views",
    }

    if indicator_id in METRIC_MAP:
        col = METRIC_MAP[indicator_id]
        rows = db.execute(
            f"SELECT date, {col} as value FROM daily_metrics WHERE date >= ? ORDER BY date",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "new_user_activation":
        rows = db.execute("""
            SELECT date(u.created_at) as date,
                   ROUND(100.0 * SUM(u.email_verified) / COUNT(*), 1) as value
            FROM users u
            WHERE date(u.created_at) >= ?
            GROUP BY date(u.created_at)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "email_verification":
        rows = db.execute("""
            SELECT date(created_at) as date,
                   ROUND(100.0 * SUM(email_verified) / COUNT(*), 1) as value
            FROM users
            WHERE date(created_at) >= ?
            GROUP BY date(created_at)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "account_verification":
        rows = db.execute("""
            SELECT date(created_at) as date,
                   ROUND(100.0 * SUM(account_verified) / COUNT(*), 1) as value
            FROM users
            WHERE date(created_at) >= ?
            GROUP BY date(created_at)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "survey_completion":
        # Proxy: profile_completed rate
        rows = db.execute("""
            SELECT date(created_at) as date,
                   ROUND(100.0 * SUM(profile_completed) / COUNT(*), 1) as value
            FROM users
            WHERE date(created_at) >= ?
            GROUP BY date(created_at)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "user_retention":
        rows = db.execute("""
            SELECT dm.date,
                   ROUND(100.0 * dm.daily_active_users / (
                       SELECT COUNT(*) FROM users u WHERE date(u.created_at) <= dm.date
                   ), 2) as value
            FROM daily_metrics dm
            WHERE dm.date >= ?
            ORDER BY dm.date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "engagement_depth":
        rows = db.execute("""
            SELECT date(timestamp) as date,
                   ROUND(1.0 * COUNT(*) / NULLIF(COUNT(DISTINCT user_id), 0), 1) as value
            FROM events
            WHERE date(timestamp) >= ?
            GROUP BY date(timestamp)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "feature_usage":
        rows = db.execute("""
            SELECT date(timestamp) as date,
                   COUNT(DISTINCT event_name) as value
            FROM events
            WHERE date(timestamp) >= ?
            GROUP BY date(timestamp)
            ORDER BY date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    if indicator_id == "platform_vitality":
        rows = db.execute("""
            SELECT dm.date,
                   ROUND(dm.total_events * 1.0 / NULLIF(dm.sessions_count, 0), 1) as value
            FROM daily_metrics dm
            WHERE dm.date >= ?
            ORDER BY dm.date
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    # Fallback: total events
    rows = db.execute(
        "SELECT date, total_events as value FROM daily_metrics WHERE date >= ? ORDER BY date",
        (cutoff,),
    ).fetchall()
    return [dict(r) for r in rows]


def query_daily_metrics(date_str):
    """Return hourly breakdown for a specific date."""
    db = get_demo_db()
    rows = db.execute("""
        SELECT
            CAST(strftime('%H', timestamp) AS INTEGER) as hour,
            COUNT(*) as events,
            COUNT(DISTINCT user_id) as users,
            COUNT(DISTINCT session_id) as sessions,
            SUM(CASE WHEN event_name='product_click' THEN 1 ELSE 0 END) as product_clicks,
            SUM(CASE WHEN event_name='checkout_complete' THEN 1 ELSE 0 END) as checkouts
        FROM events
        WHERE date(timestamp) = ?
        GROUP BY strftime('%H', timestamp)
        ORDER BY hour
    """, (date_str,)).fetchall()

    result = []
    for r in rows:
        result.append(dict(r))
    return result


def query_journey_tree(days=30, depth=4, min_users=10):
    """Build a hierarchical journey tree from event sequences."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    rows = db.execute("""
        SELECT user_id, event_name, timestamp
        FROM events
        WHERE date(timestamp) >= ?
        ORDER BY user_id, timestamp
        LIMIT 200000
    """, (cutoff,)).fetchall()

    # Build per-user sequences
    user_sequences = {}
    for r in rows:
        uid = r["user_id"]
        if uid not in user_sequences:
            user_sequences[uid] = []
        user_sequences[uid].append(r["event_name"])

    # Build tree
    tree = {}
    for uid, seq in user_sequences.items():
        # Deduplicate consecutive
        deduped = [seq[0]]
        for e in seq[1:]:
            if e != deduped[-1]:
                deduped.append(e)
        path = deduped[:depth]
        node = tree
        for step in path:
            if step not in node:
                node[step] = {"_count": 0, "_children": {}}
            node[step]["_count"] += 1
            node = node[step]["_children"]

    def tree_to_list(node, level=0):
        result = []
        for name, data in sorted(node.items(), key=lambda x: -x[1]["_count"]):
            if data["_count"] < min_users:
                continue
            entry = {"name": name, "count": data["_count"], "level": level, "children": []}
            if data["_children"]:
                entry["children"] = tree_to_list(data["_children"], level + 1)
            result.append(entry)
        return result

    return tree_to_list(tree)


def query_funnel(steps, days=30):
    """Compute funnel counts for a sequence of event steps."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    if not steps:
        return []

    # Get all users who did the first step
    result = []
    prev_users = None

    for step in steps:
        if prev_users is None:
            rows = db.execute("""
                SELECT DISTINCT user_id FROM events
                WHERE event_name = ? AND date(timestamp) >= ?
            """, (step, cutoff)).fetchall()
        else:
            placeholders = ",".join(["?"] * len(prev_users))
            rows = db.execute(f"""
                SELECT DISTINCT user_id FROM events
                WHERE event_name = ? AND date(timestamp) >= ?
                AND user_id IN ({placeholders})
            """, (step, cutoff, *prev_users)).fetchall()

        current_users = [r["user_id"] for r in rows]
        result.append({"step": step, "count": len(current_users)})
        prev_users = current_users
        if not prev_users:
            # Fill remaining steps with 0
            for remaining_step in steps[steps.index(step) + 1:]:
                result.append({"step": remaining_step, "count": 0})
            break

    return result


def query_event_stats(days=30):
    """Return event type distribution."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    rows = db.execute("""
        SELECT event_name, COUNT(*) as count, COUNT(DISTINCT user_id) as users
        FROM events
        WHERE date(timestamp) >= ?
        GROUP BY event_name
        ORDER BY count DESC
    """, (cutoff,)).fetchall()
    return [dict(r) for r in rows]


def query_user_journey(uid, days=90):
    """Return a specific user's event timeline."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    rows = db.execute("""
        SELECT event_id, event_name, timestamp, session_id
        FROM events
        WHERE user_id = ? AND date(timestamp) >= ?
        ORDER BY timestamp
        LIMIT 500
    """, (uid, cutoff)).fetchall()

    user_info = db.execute(
        "SELECT * FROM users WHERE user_id = ?", (uid,)
    ).fetchone()

    return {
        "user": dict(user_info) if user_info else None,
        "events": [dict(r) for r in rows],
    }


def query_top_journeys(days=30, limit=20):
    """Return most common event paths."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    rows = db.execute("""
        SELECT user_id, event_name, timestamp
        FROM events
        WHERE date(timestamp) >= ?
        ORDER BY user_id, timestamp
        LIMIT 200000
    """, (cutoff,)).fetchall()

    path_counts = {}
    current_uid = None
    current_path = []
    for r in rows:
        if r["user_id"] != current_uid:
            if current_path and len(current_path) >= 2:
                key = " -> ".join(current_path[:5])
                path_counts[key] = path_counts.get(key, 0) + 1
            current_uid = r["user_id"]
            current_path = [r["event_name"]]
        else:
            if not current_path or r["event_name"] != current_path[-1]:
                current_path.append(r["event_name"])

    # Last user
    if current_path and len(current_path) >= 2:
        key = " -> ".join(current_path[:5])
        path_counts[key] = path_counts.get(key, 0) + 1

    sorted_paths = sorted(path_counts.items(), key=lambda x: -x[1])[:limit]
    return [{"path": p, "count": c} for p, c in sorted_paths]


def query_suspicious(days=30):
    """Identify suspicious activity patterns."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    # Users with abnormally high event counts
    rows = db.execute("""
        SELECT user_id, COUNT(*) as event_count,
               COUNT(DISTINCT event_name) as unique_events,
               COUNT(DISTINCT session_id) as session_count
        FROM events
        WHERE date(timestamp) >= ?
        GROUP BY user_id
        HAVING event_count > 200
        ORDER BY event_count DESC
        LIMIT 50
    """, (cutoff,)).fetchall()

    results = []
    for r in rows:
        user = db.execute("SELECT full_name, email, platform FROM users WHERE user_id = ?", (r["user_id"],)).fetchone()
        results.append({
            "user_id": r["user_id"],
            "event_count": r["event_count"],
            "unique_events": r["unique_events"],
            "session_count": r["session_count"],
            "full_name": user["full_name"] if user else "Unknown",
            "email": user["email"] if user else "",
            "platform": user["platform"] if user else "",
        })
    return results


def query_demographics(event_name=None, days=30):
    """Return demographics breakdown, optionally filtered by event."""
    db = get_demo_db()
    cutoff = _date_n_days_ago(days)

    if event_name:
        rows = db.execute("""
            SELECT u.region, u.platform, u.acquisition_source, COUNT(DISTINCT u.user_id) as count
            FROM users u
            JOIN events e ON u.user_id = e.user_id
            WHERE e.event_name = ? AND date(e.timestamp) >= ?
            GROUP BY u.region, u.platform, u.acquisition_source
        """, (event_name, cutoff)).fetchall()
    else:
        rows = db.execute("""
            SELECT region, platform, acquisition_source, COUNT(*) as count
            FROM users
            GROUP BY region, platform, acquisition_source
        """).fetchall()

    regions = {}
    platforms = {}
    sources = {}
    for r in rows:
        regions[r["region"]] = regions.get(r["region"], 0) + r["count"]
        platforms[r["platform"]] = platforms.get(r["platform"], 0) + r["count"]
        sources[r["acquisition_source"]] = sources.get(r["acquisition_source"], 0) + r["count"]

    return {
        "regions": regions,
        "platforms": platforms,
        "sources": sources,
    }
