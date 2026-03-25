#!/usr/bin/env python3
"""Generate realistic demo data for PlatformWatch.

Run standalone:  python seed_data.py
"""

import os
import sys
import sqlite3
import random
import math
import uuid
import datetime

SEED = 42
random.seed(SEED)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "demo.db")

# ---------- Name lists (no faker needed) ----------
FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
    "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Christopher", "Karen", "Charles", "Lisa", "Daniel", "Nancy",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Andrew", "Emily", "Paul", "Donna", "Joshua", "Michelle",
    "Kenneth", "Carol", "Kevin", "Amanda", "Brian", "Dorothy", "George", "Melissa",
    "Timothy", "Deborah", "Ronald", "Stephanie", "Edward", "Rebecca", "Jason", "Sharon",
    "Jeffrey", "Laura", "Ryan", "Cynthia", "Jacob", "Kathleen", "Gary", "Amy",
    "Nicholas", "Angela", "Eric", "Shirley", "Jonathan", "Anna", "Stephen", "Brenda",
    "Larry", "Pamela", "Justin", "Emma", "Scott", "Nicole", "Brandon", "Helen",
    "Benjamin", "Samantha", "Samuel", "Katherine", "Raymond", "Christine", "Gregory", "Debra",
    "Frank", "Rachel", "Alexander", "Carolyn", "Patrick", "Janet", "Jack", "Catherine",
    "Dennis", "Maria", "Jerry", "Heather", "Tyler", "Diane", "Aaron", "Ruth",
    "Jose", "Julie", "Adam", "Olivia", "Nathan", "Joyce", "Henry", "Virginia",
    "Peter", "Victoria", "Zachary", "Kelly", "Douglas", "Lauren", "Harold", "Christina",
    "Carl", "Joan", "Arthur", "Evelyn", "Gerald", "Judith", "Roger", "Megan",
    "Keith", "Andrea", "Jeremy", "Cheryl", "Terry", "Hannah", "Lawrence", "Jacqueline",
    "Sean", "Martha", "Christian", "Gloria", "Albert", "Teresa", "Joe", "Ann",
    "Ethan", "Sara", "Austin", "Madison", "Jesse", "Frances", "Willie", "Kathryn",
    "Billy", "Janice", "Bryan", "Jean", "Bruce", "Abigail", "Jordan", "Alice",
    "Ralph", "Judy", "Roy", "Sophia", "Noah", "Grace", "Dylan", "Denise",
    "Eugene", "Amber", "Wayne", "Doris", "Alan", "Marilyn", "Russell", "Danielle",
    "Philip", "Beverly", "Harry", "Isabella", "Vincent", "Theresa", "Bobby", "Diana",
    "Johnny", "Natalie", "Logan", "Brittany", "Liam", "Charlotte", "Mason", "Marie",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill",
    "Flores", "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell",
    "Mitchell", "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz",
    "Parker", "Cruz", "Edwards", "Collins", "Reyes", "Stewart", "Morris", "Morales",
    "Murphy", "Cook", "Rogers", "Gutierrez", "Ortiz", "Morgan", "Cooper", "Peterson",
    "Bailey", "Reed", "Kelly", "Howard", "Ramos", "Kim", "Cox", "Ward",
    "Richardson", "Watson", "Brooks", "Chavez", "Wood", "James", "Bennett", "Gray",
    "Mendoza", "Ruiz", "Hughes", "Price", "Alvarez", "Castillo", "Sanders", "Patel",
    "Myers", "Long", "Ross", "Foster", "Jimenez", "Powell", "Jenkins", "Perry",
    "Russell", "Sullivan", "Bell", "Coleman", "Butler", "Henderson", "Barnes", "Gonzales",
    "Fisher", "Vasquez", "Simmons", "Griffin", "McDaniel", "Chapman", "Ford", "Hamilton",
    "Graham", "Sullivan", "Wallace", "Woods", "Cole", "West", "Jordan", "Owens",
]

REGIONS = {
    "Northeast": ["New York", "Pennsylvania", "New Jersey", "Massachusetts", "Connecticut", "Maine", "Vermont", "New Hampshire", "Rhode Island"],
    "Southeast": ["Florida", "Georgia", "North Carolina", "Virginia", "Tennessee", "South Carolina", "Alabama", "Louisiana", "Mississippi", "Kentucky"],
    "Midwest": ["Illinois", "Ohio", "Michigan", "Indiana", "Wisconsin", "Minnesota", "Iowa", "Missouri", "Kansas", "Nebraska"],
    "West": ["California", "Washington", "Oregon", "Colorado", "Arizona", "Nevada", "Utah", "Hawaii", "Alaska", "Idaho"],
    "Southwest": ["Texas", "New Mexico", "Oklahoma", "Arkansas"],
}
REGION_WEIGHTS = [0.22, 0.22, 0.20, 0.24, 0.12]

PLATFORMS = ["web", "ios", "android"]
PLATFORM_WEIGHTS = [0.30, 0.40, 0.30]

ACQUISITION_SOURCES = ["organic", "paid", "referral", "social"]
ACQUISITION_WEIGHTS = [0.40, 0.25, 0.20, 0.15]

EVENT_TYPES = [
    "page_view", "product_click", "product_detail_view", "product_favorite",
    "product_share", "search_typed", "search_result_click", "checkout_start",
    "checkout_complete", "campaign_view", "campaign_action", "campaign_complete",
    "profile_view", "profile_update", "login", "logout",
    "notification_click", "registration",
]

EVENT_WEIGHTS = [
    25, 15, 10, 4, 2, 8, 6, 3, 1.5, 5, 3, 1, 4, 2, 8, 6, 3, 2,
]

NUM_USERS = 15000
TARGET_EVENTS = 500000
TARGET_SESSIONS = 80000
DAYS_BACK = 365

# Reference "today" for reproducibility
TODAY = datetime.date(2026, 3, 25)
START_DATE = TODAY - datetime.timedelta(days=DAYS_BACK)

# Anomaly periods (relative to START_DATE)
# Bad week in early March 2026 (day ~340-347), dip in May 2025 (day ~50-57), spike in Dec 2025 (day ~270-277)
ANOMALY_PERIODS = [
    (340, 347, 0.45),   # bad week in March 2026
    (50, 57, 0.55),     # dip in May 2025
    (270, 277, 1.6),    # spike in December 2025
]


def anomaly_factor(day_offset):
    """Return multiplier for a given day offset from START_DATE."""
    for start, end, factor in ANOMALY_PERIODS:
        if start <= day_offset <= end:
            return factor
    return 1.0


def growth_curve(day_offset):
    """Sigmoid-ish growth: more users sign up later."""
    t = day_offset / DAYS_BACK
    return 0.4 + 0.6 * (1 / (1 + math.exp(-8 * (t - 0.4))))


def hour_weight(hour):
    """Temporal pattern: peaks at 10am and 8pm."""
    morning = math.exp(-0.5 * ((hour - 10) / 3) ** 2)
    evening = math.exp(-0.5 * ((hour - 20) / 2.5) ** 2)
    return 0.2 + morning + evening


def weekday_weight(dow):
    """0=Mon ... 6=Sun.  Weekdays higher than weekends."""
    if dow < 5:
        return 1.0
    return 0.65


def random_name():
    return random.choice(FIRST_NAMES) + " " + random.choice(LAST_NAMES)


def random_email(full_name, idx):
    parts = full_name.lower().split()
    return f"{parts[0]}.{parts[1]}{idx}@example.com"


def create_schema(conn):
    conn.executescript("""
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS events;
        DROP TABLE IF EXISTS sessions;
        DROP TABLE IF EXISTS daily_metrics;

        CREATE TABLE users (
            user_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at TEXT NOT NULL,
            email_verified INTEGER DEFAULT 0,
            profile_completed INTEGER DEFAULT 0,
            account_verified INTEGER DEFAULT 0,
            platform TEXT NOT NULL,
            acquisition_source TEXT NOT NULL,
            region TEXT NOT NULL,
            state TEXT NOT NULL
        );

        CREATE TABLE events (
            event_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            event_name TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            session_id TEXT NOT NULL
        );

        CREATE TABLE sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            event_count INTEGER DEFAULT 0,
            platform TEXT NOT NULL
        );

        CREATE TABLE daily_metrics (
            date TEXT PRIMARY KEY,
            daily_active_users INTEGER,
            total_events INTEGER,
            new_signups INTEGER,
            product_clicks INTEGER,
            checkouts INTEGER,
            searches INTEGER,
            campaign_views INTEGER,
            sessions_count INTEGER
        );

        CREATE INDEX idx_events_user ON events(user_id);
        CREATE INDEX idx_events_timestamp ON events(timestamp);
        CREATE INDEX idx_events_name ON events(event_name);
        CREATE INDEX idx_events_session ON events(session_id);
        CREATE INDEX idx_sessions_user ON sessions(user_id);
        CREATE INDEX idx_users_created ON users(created_at);
    """)


def generate_users(conn):
    print("Generating users...")
    users = []
    day_weights = []
    for d in range(DAYS_BACK):
        day_weights.append(growth_curve(d) * anomaly_factor(d))
    total_w = sum(day_weights)
    day_probs = [w / total_w for w in day_weights]

    for i in range(NUM_USERS):
        uid = str(uuid.UUID(int=random.getrandbits(128), version=4))
        name = random_name()
        email = random_email(name, i)

        day_offset = random.choices(range(DAYS_BACK), weights=day_probs, k=1)[0]
        dt = START_DATE + datetime.timedelta(days=day_offset, hours=random.randint(0, 23), minutes=random.randint(0, 59))
        created_at = dt.isoformat()

        region = random.choices(list(REGIONS.keys()), weights=REGION_WEIGHTS, k=1)[0]
        state = random.choice(REGIONS[region])
        platform = random.choices(PLATFORMS, weights=PLATFORM_WEIGHTS, k=1)[0]
        source = random.choices(ACQUISITION_SOURCES, weights=ACQUISITION_WEIGHTS, k=1)[0]

        email_verified = 1 if random.random() < 0.82 else 0
        profile_completed = 1 if random.random() < 0.65 else 0
        account_verified = 1 if random.random() < 0.35 else 0

        users.append((uid, name, email, created_at, email_verified, profile_completed, account_verified, platform, source, region, state))

        if (i + 1) % 5000 == 0:
            print(f"  {i + 1}/{NUM_USERS} users")

    conn.executemany(
        "INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?,?)", users
    )
    conn.commit()
    return users


def generate_events_and_sessions(conn, users):
    print("Generating events and sessions...")

    # Power-law: assign activity level per user
    activity_levels = []
    for _ in users:
        r = random.random()
        if r < 0.05:
            level = random.randint(200, 600)  # power users
        elif r < 0.20:
            level = random.randint(50, 199)
        elif r < 0.55:
            level = random.randint(10, 49)
        else:
            level = random.randint(1, 9)
        activity_levels.append(level)

    total_planned = sum(activity_levels)
    scale = TARGET_EVENTS / total_planned

    all_events = []
    all_sessions = []
    event_count = 0
    session_count = 0

    for idx, (uid, name, email, created_at, *_rest) in enumerate(users):
        user_platform = users[idx][7]
        n_events = max(1, int(activity_levels[idx] * scale))
        user_created = datetime.datetime.fromisoformat(created_at)

        days_available = (datetime.datetime.combine(TODAY, datetime.time()) - user_created).days
        if days_available < 1:
            days_available = 1

        # Group events into sessions
        events_remaining = n_events
        while events_remaining > 0:
            session_size = min(events_remaining, random.randint(2, 15))
            session_id = str(uuid.UUID(int=random.getrandbits(128), version=4))

            day_offset = random.randint(0, days_available - 1)
            session_date = user_created + datetime.timedelta(days=day_offset)
            dow = session_date.weekday()

            # Apply temporal patterns
            af = anomaly_factor((session_date.date() - START_DATE).days)
            ww = weekday_weight(dow)
            if random.random() > af * ww * 0.8:
                if af < 1.0:
                    events_remaining -= session_size
                    continue

            hour = random.choices(range(24), weights=[hour_weight(h) for h in range(24)], k=1)[0]
            base_ts = session_date.replace(hour=hour, minute=random.randint(0, 59), second=random.randint(0, 59))

            session_events = []
            ts = base_ts
            for _ in range(session_size):
                etype = random.choices(EVENT_TYPES, weights=EVENT_WEIGHTS, k=1)[0]
                eid = str(uuid.UUID(int=random.getrandbits(128), version=4))
                session_events.append((eid, uid, etype, ts.isoformat(), session_id))
                ts += datetime.timedelta(seconds=random.randint(5, 300))

            end_ts = ts
            all_sessions.append((session_id, uid, base_ts.isoformat(), end_ts.isoformat(), session_size, user_platform))
            all_events.extend(session_events)
            events_remaining -= session_size
            session_count += 1

        event_count += n_events
        if (idx + 1) % 5000 == 0:
            print(f"  {idx + 1}/{NUM_USERS} users processed, {len(all_events)} events, {len(all_sessions)} sessions")

    # Trim to targets
    if len(all_events) > TARGET_EVENTS:
        random.shuffle(all_events)
        all_events = all_events[:TARGET_EVENTS]
    if len(all_sessions) > TARGET_SESSIONS:
        random.shuffle(all_sessions)
        all_sessions = all_sessions[:TARGET_SESSIONS]

    print(f"  Inserting {len(all_events)} events...")
    batch = 5000
    for i in range(0, len(all_events), batch):
        conn.executemany("INSERT OR IGNORE INTO events VALUES (?,?,?,?,?)", all_events[i:i + batch])
    conn.commit()

    print(f"  Inserting {len(all_sessions)} sessions...")
    for i in range(0, len(all_sessions), batch):
        conn.executemany("INSERT OR IGNORE INTO sessions VALUES (?,?,?,?,?,?)", all_sessions[i:i + batch])
    conn.commit()

    return all_events


def generate_daily_metrics(conn):
    print("Generating daily metrics from events...")
    conn.execute("""
        INSERT INTO daily_metrics
        SELECT
            date(timestamp) as date,
            COUNT(DISTINCT user_id) as daily_active_users,
            COUNT(*) as total_events,
            0 as new_signups,
            SUM(CASE WHEN event_name='product_click' THEN 1 ELSE 0 END) as product_clicks,
            SUM(CASE WHEN event_name='checkout_complete' THEN 1 ELSE 0 END) as checkouts,
            SUM(CASE WHEN event_name IN ('search_typed','search_result_click') THEN 1 ELSE 0 END) as searches,
            SUM(CASE WHEN event_name='campaign_view' THEN 1 ELSE 0 END) as campaign_views,
            COUNT(DISTINCT session_id) as sessions_count
        FROM events
        GROUP BY date(timestamp)
        ORDER BY date
    """)

    # Fill in new_signups from users table
    conn.execute("""
        UPDATE daily_metrics SET new_signups = (
            SELECT COUNT(*) FROM users WHERE date(users.created_at) = daily_metrics.date
        )
    """)
    conn.commit()
    print("  Daily metrics generated.")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")

    create_schema(conn)
    users = generate_users(conn)
    generate_events_and_sessions(conn, users)
    generate_daily_metrics(conn)

    # Quick stats
    row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    print(f"\nUsers: {row[0]}")
    row = conn.execute("SELECT COUNT(*) FROM events").fetchone()
    print(f"Events: {row[0]}")
    row = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()
    print(f"Sessions: {row[0]}")
    row = conn.execute("SELECT COUNT(*) FROM daily_metrics").fetchone()
    print(f"Daily metrics rows: {row[0]}")

    conn.close()
    print(f"\nDemo database created at {DB_PATH}")


if __name__ == "__main__":
    main()
