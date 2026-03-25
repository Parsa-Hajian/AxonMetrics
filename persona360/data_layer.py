"""SQLite query layer for Persona360 demo data."""

import sqlite3
import pandas as pd
from config import DEMO_DB


def get_demo_db():
    """Return a connection to the demo database."""
    conn = sqlite3.connect(DEMO_DB)
    conn.row_factory = sqlite3.Row
    return conn


def load_contacts_base() -> pd.DataFrame:
    """Load full user table with computed fields."""
    conn = sqlite3.connect(DEMO_DB)

    users = pd.read_sql_query("SELECT * FROM users", conn)

    # Compute event counts per user
    event_stats = pd.read_sql_query("""
        SELECT user_id,
               COUNT(*) as event_count,
               COUNT(DISTINCT date(timestamp)) as active_days,
               MAX(timestamp) as last_event_ts,
               MIN(timestamp) as first_event_ts
        FROM events
        GROUP BY user_id
    """, conn)

    # Compute order stats
    order_stats = pd.read_sql_query("""
        SELECT user_id,
               COUNT(*) as order_count,
               SUM(total_amount) as total_spent,
               AVG(total_amount) as avg_order_value
        FROM orders
        GROUP BY user_id
    """, conn)

    conn.close()

    # Merge
    users = users.merge(event_stats, on="user_id", how="left")
    users = users.merge(order_stats, on="user_id", how="left")

    # Fill NaN for users with no events/orders
    users["event_count"] = users["event_count"].fillna(0).astype(int)
    users["active_days"] = users["active_days"].fillna(0).astype(int)
    users["order_count"] = users["order_count"].fillna(0).astype(int)
    users["total_spent"] = users["total_spent"].fillna(0.0)
    users["avg_order_value"] = users["avg_order_value"].fillna(0.0)
    users["last_event_ts"] = users["last_event_ts"].fillna("")
    users["first_event_ts"] = users["first_event_ts"].fillna("")

    # Days since last event
    now = pd.Timestamp.now()
    users["days_since_last_event"] = users["last_event_ts"].apply(
        lambda x: (now - pd.Timestamp(x)).days if x else 999
    )

    # Days since registration
    users["days_since_registration"] = users["registration_date"].apply(
        lambda x: (now - pd.Timestamp(x)).days if x else 0
    )

    return users


def query_segment_data(segment_slug: str) -> pd.DataFrame:
    """Load data relevant to a specific segment. Returns user-level DataFrame."""
    return load_contacts_base()


def query_events_for_users(user_ids: list, days: int = 365) -> pd.DataFrame:
    """Load events for specific users within N days."""
    conn = sqlite3.connect(DEMO_DB)
    if not user_ids:
        conn.close()
        return pd.DataFrame()

    placeholders = ",".join("?" * len(user_ids))
    df = pd.read_sql_query(
        f"""SELECT * FROM events
            WHERE user_id IN ({placeholders})
              AND timestamp >= date('now', '-{days} days')
            ORDER BY timestamp""",
        conn,
        params=user_ids,
    )
    conn.close()
    return df


def query_orders_for_users(user_ids: list) -> pd.DataFrame:
    """Load orders for specific users."""
    conn = sqlite3.connect(DEMO_DB)
    if not user_ids:
        conn.close()
        return pd.DataFrame()

    placeholders = ",".join("?" * len(user_ids))
    df = pd.read_sql_query(
        f"SELECT * FROM orders WHERE user_id IN ({placeholders}) ORDER BY order_date",
        conn,
        params=user_ids,
    )
    conn.close()
    return df


def query_campaign_data(user_ids: list = None) -> pd.DataFrame:
    """Load campaign interactions. If user_ids is None, load all."""
    conn = sqlite3.connect(DEMO_DB)
    if user_ids is not None:
        if not user_ids:
            conn.close()
            return pd.DataFrame()
        placeholders = ",".join("?" * len(user_ids))
        df = pd.read_sql_query(
            f"SELECT * FROM campaign_interactions WHERE user_id IN ({placeholders}) ORDER BY timestamp",
            conn,
            params=user_ids,
        )
    else:
        df = pd.read_sql_query("SELECT * FROM campaign_interactions ORDER BY timestamp", conn)
    conn.close()
    return df


def query_top_categories(user_ids: list) -> pd.DataFrame:
    """Get top category per user from orders + events."""
    conn = sqlite3.connect(DEMO_DB)
    if not user_ids:
        conn.close()
        return pd.DataFrame()

    placeholders = ",".join("?" * len(user_ids))
    df = pd.read_sql_query(
        f"""SELECT user_id, category, COUNT(*) as cnt
            FROM orders
            WHERE user_id IN ({placeholders})
            GROUP BY user_id, category
            ORDER BY user_id, cnt DESC""",
        conn,
        params=user_ids,
    )
    conn.close()
    return df
