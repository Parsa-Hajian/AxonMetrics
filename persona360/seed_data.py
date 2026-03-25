#!/usr/bin/env python3
"""Generate demo data for Persona360 in data/demo.db.

Run independently:  python seed_data.py
"""

import os
import sys
import sqlite3
import random
import math
import hashlib
from datetime import datetime, timedelta

# ── Configuration ─────────────────────────────────────────────

SEED = 42
NUM_USERS = 25_000
TARGET_EVENTS = 800_000
TARGET_ORDERS = 12_000
TARGET_CAMPAIGNS = 30_000

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DEMO_DB = os.path.join(DATA_DIR, "demo.db")

os.makedirs(DATA_DIR, exist_ok=True)

# ── Reference data ────────────────────────────────────────────

CATEGORIES = [
    "Technology", "Fashion", "Food & Dining", "Travel", "Entertainment",
    "Health & Beauty", "Home & Living", "Sports", "Education", "Finance",
]

EVENT_TYPES = [
    "page_view", "product_view", "product_click", "add_to_cart", "purchase",
    "review_submit", "wishlist_add", "category_browse", "search_typed",
    "search_result_click", "campaign_view", "campaign_action", "profile_view",
    "profile_update", "login", "logout", "registration",
]

# Event weights (power-law-ish)
EVENT_WEIGHTS = [
    30, 20, 15, 8, 3, 2, 4, 10, 6, 4, 5, 2, 3, 1, 8, 7, 1,
]

CAMPAIGN_TYPES = ["email", "push", "social", "display"]
INTERACTION_TYPES = ["view", "click", "convert"]
INTERACTION_WEIGHTS = [60, 30, 10]

ACQUISITION_SOURCES = ["organic", "paid", "referral", "social", "partner"]
ACQUISITION_WEIGHTS = [35, 25, 15, 15, 10]

PLATFORMS = ["web", "ios", "android"]
PLATFORM_WEIGHTS = [50, 30, 20]

# US states and regions
REGIONS = {
    "Northeast": {
        "New York": ["New York", "Buffalo", "Rochester", "Albany", "Syracuse"],
        "Massachusetts": ["Boston", "Worcester", "Springfield", "Cambridge", "Lowell"],
        "Pennsylvania": ["Philadelphia", "Pittsburgh", "Allentown", "Erie", "Reading"],
        "New Jersey": ["Newark", "Jersey City", "Paterson", "Elizabeth", "Trenton"],
        "Connecticut": ["Hartford", "New Haven", "Stamford", "Bridgeport", "Waterbury"],
        "Rhode Island": ["Providence", "Warwick", "Cranston"],
        "Vermont": ["Burlington", "Montpelier"],
        "New Hampshire": ["Manchester", "Concord", "Nashua"],
        "Maine": ["Portland", "Augusta", "Bangor"],
    },
    "Southeast": {
        "Florida": ["Miami", "Orlando", "Tampa", "Jacksonville", "Fort Lauderdale"],
        "Georgia": ["Atlanta", "Savannah", "Augusta", "Columbus", "Macon"],
        "North Carolina": ["Charlotte", "Raleigh", "Durham", "Greensboro", "Winston-Salem"],
        "Virginia": ["Richmond", "Virginia Beach", "Norfolk", "Arlington", "Alexandria"],
        "South Carolina": ["Charleston", "Columbia", "Greenville", "Myrtle Beach"],
        "Tennessee": ["Nashville", "Memphis", "Knoxville", "Chattanooga"],
        "Alabama": ["Birmingham", "Montgomery", "Mobile", "Huntsville"],
        "Mississippi": ["Jackson", "Gulfport", "Hattiesburg"],
        "Louisiana": ["New Orleans", "Baton Rouge", "Shreveport"],
        "Kentucky": ["Louisville", "Lexington", "Bowling Green"],
        "West Virginia": ["Charleston", "Huntington", "Morgantown"],
    },
    "Midwest": {
        "Illinois": ["Chicago", "Springfield", "Peoria", "Rockford", "Naperville"],
        "Ohio": ["Columbus", "Cleveland", "Cincinnati", "Toledo", "Akron"],
        "Michigan": ["Detroit", "Grand Rapids", "Ann Arbor", "Lansing", "Flint"],
        "Indiana": ["Indianapolis", "Fort Wayne", "Evansville", "South Bend"],
        "Wisconsin": ["Milwaukee", "Madison", "Green Bay"],
        "Minnesota": ["Minneapolis", "Saint Paul", "Rochester", "Duluth"],
        "Iowa": ["Des Moines", "Cedar Rapids", "Davenport"],
        "Missouri": ["Kansas City", "St. Louis", "Springfield", "Columbia"],
        "Kansas": ["Wichita", "Overland Park", "Kansas City", "Topeka"],
        "Nebraska": ["Omaha", "Lincoln"],
        "North Dakota": ["Fargo", "Bismarck"],
        "South Dakota": ["Sioux Falls", "Rapid City"],
    },
    "West": {
        "California": ["Los Angeles", "San Francisco", "San Diego", "San Jose", "Sacramento"],
        "Washington": ["Seattle", "Spokane", "Tacoma", "Vancouver"],
        "Oregon": ["Portland", "Eugene", "Salem", "Bend"],
        "Colorado": ["Denver", "Colorado Springs", "Aurora", "Boulder"],
        "Utah": ["Salt Lake City", "Provo", "Ogden"],
        "Nevada": ["Las Vegas", "Reno", "Henderson"],
        "Hawaii": ["Honolulu", "Hilo"],
        "Alaska": ["Anchorage", "Fairbanks", "Juneau"],
        "Idaho": ["Boise", "Nampa", "Idaho Falls"],
        "Montana": ["Billings", "Missoula", "Great Falls"],
        "Wyoming": ["Cheyenne", "Casper"],
    },
    "Southwest": {
        "Texas": ["Houston", "Dallas", "Austin", "San Antonio", "Fort Worth"],
        "Arizona": ["Phoenix", "Tucson", "Mesa", "Scottsdale", "Chandler"],
        "New Mexico": ["Albuquerque", "Santa Fe", "Las Cruces"],
        "Oklahoma": ["Oklahoma City", "Tulsa", "Norman"],
        "Arkansas": ["Little Rock", "Fayetteville", "Fort Smith"],
    },
}

# Region weights (population-proportional-ish)
REGION_WEIGHTS = {
    "Northeast": 20, "Southeast": 25, "Midwest": 18, "West": 25, "Southwest": 12,
}

# State population weights within regions (rough proportions)
STATE_WEIGHTS = {}
for region, states in REGIONS.items():
    total = len(states)
    for i, state in enumerate(states):
        # First few states in each region are bigger
        STATE_WEIGHTS[(region, state)] = max(1, total - i)

FIRST_NAMES_M = [
    "James", "John", "Robert", "Michael", "David", "William", "Richard", "Joseph",
    "Thomas", "Charles", "Christopher", "Daniel", "Matthew", "Anthony", "Mark",
    "Donald", "Steven", "Andrew", "Paul", "Joshua", "Kenneth", "Kevin", "Brian",
    "George", "Timothy", "Ronald", "Edward", "Jason", "Jeffrey", "Ryan",
    "Jacob", "Gary", "Nicholas", "Eric", "Jonathan", "Stephen", "Larry",
    "Justin", "Scott", "Brandon", "Benjamin", "Samuel", "Raymond", "Gregory",
    "Frank", "Alexander", "Patrick", "Jack", "Dennis", "Jerry",
]

FIRST_NAMES_F = [
    "Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Elizabeth", "Susan",
    "Jessica", "Sarah", "Karen", "Lisa", "Nancy", "Betty", "Margaret", "Sandra",
    "Ashley", "Dorothy", "Kimberly", "Emily", "Donna", "Michelle", "Carol",
    "Amanda", "Melissa", "Deborah", "Stephanie", "Rebecca", "Sharon", "Laura",
    "Cynthia", "Kathleen", "Amy", "Angela", "Shirley", "Anna", "Brenda",
    "Pamela", "Emma", "Nicole", "Helen", "Samantha", "Katherine", "Christine",
    "Debra", "Rachel", "Carolyn", "Janet", "Catherine", "Maria", "Heather",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson",
    "Walker", "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen",
    "Hill", "Flores", "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera",
    "Campbell", "Mitchell", "Carter", "Roberts", "Turner", "Phillips", "Parker",
    "Evans", "Edwards", "Collins", "Stewart", "Morris", "Murphy", "Cook",
    "Rogers", "Morgan", "Peterson", "Cooper", "Reed", "Bailey", "Bell", "Gomez",
]

CAMPAIGN_NAMES = [
    "Spring Sale 2025", "Summer Blowout", "Back to Basics", "Holiday Special",
    "Flash Friday", "New Year Kickoff", "Valentine's Promo", "Easter Deals",
    "Black Friday Preview", "Cyber Monday", "Loyalty Rewards", "Refer a Friend",
    "Welcome Series", "Win-Back Campaign", "Product Launch", "Seasonal Clearance",
    "VIP Exclusive", "Anniversary Sale", "Membership Drive", "Brand Awareness",
]


def weighted_choice(items, weights, rng):
    return rng.choices(items, weights=weights, k=1)[0]


def generate_users(rng, now):
    """Generate 25,000 users."""
    users = []
    region_list = list(REGION_WEIGHTS.keys())
    region_wts = list(REGION_WEIGHTS.values())

    for i in range(1, NUM_USERS + 1):
        # Gender
        g_roll = rng.random()
        if g_roll < 0.48:
            gender = "M"
            first = rng.choice(FIRST_NAMES_M)
        elif g_roll < 0.96:
            gender = "F"
            first = rng.choice(FIRST_NAMES_F)
        else:
            gender = "Other"
            first = rng.choice(FIRST_NAMES_M + FIRST_NAMES_F)

        last = rng.choice(LAST_NAMES)
        full_name = f"{first} {last}"

        # Age: normal distribution centered at 32, std 10, clamped 18-65
        age = int(rng.gauss(32, 10))
        age = max(18, min(65, age))

        # Location
        region = weighted_choice(region_list, region_wts, rng)
        states_in_region = list(REGIONS[region].keys())
        state_wts = [STATE_WEIGHTS.get((region, s), 1) for s in states_in_region]
        state = weighted_choice(states_in_region, state_wts, rng)
        city = rng.choice(REGIONS[region][state])

        # Registration date: spread over 365 days
        days_ago = rng.randint(0, 365)
        reg_date = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d")

        # Acquisition source
        acq = weighted_choice(ACQUISITION_SOURCES, ACQUISITION_WEIGHTS, rng)

        # User type
        ut_roll = rng.random()
        if ut_roll < 0.70:
            user_type = "Free"
        elif ut_roll < 0.95:
            user_type = "Premium"
        else:
            user_type = "Enterprise"

        # Account status
        st_roll = rng.random()
        if st_roll < 0.65:
            status = "Active"
        elif st_roll < 0.85:
            status = "Inactive"
        else:
            status = "Churned"

        platform = weighted_choice(PLATFORMS, PLATFORM_WEIGHTS, rng)

        email = f"{first.lower()}.{last.lower()}{i}@example.com"

        email_verified = 1 if rng.random() < 0.80 else 0
        profile_completed = 1 if rng.random() < 0.60 else 0
        account_verified = 1 if (email_verified and profile_completed and rng.random() < 0.70) else 0

        mkt_email = 1 if rng.random() < 0.65 else 0
        mkt_push = 1 if rng.random() < 0.45 else 0
        analytics = 1 if rng.random() < 0.75 else 0
        third_party = 1 if rng.random() < 0.30 else 0

        users.append((
            i, full_name, email, age, gender, city, state, region, "US",
            reg_date, acq, user_type, status, email_verified, profile_completed,
            account_verified, platform, mkt_email, mkt_push, analytics, third_party,
        ))

    return users


def generate_events(rng, users, now):
    """Generate ~800,000 events with power-law distribution."""
    events = []
    event_id = 0

    # Assign activity levels per user (power-law: most users few events, some many)
    activity_levels = []
    for _ in range(NUM_USERS):
        # Pareto-ish distribution
        level = rng.paretovariate(1.2)
        level = min(level, 200)  # cap
        activity_levels.append(level)

    # Normalize to hit target
    total_raw = sum(activity_levels)
    scale = TARGET_EVENTS / total_raw

    for idx, user_row in enumerate(users):
        user_id = user_row[0]
        reg_date_str = user_row[9]
        reg_date = datetime.strptime(reg_date_str, "%Y-%m-%d")
        status = user_row[12]

        n_events = max(0, int(activity_levels[idx] * scale))

        if status == "Churned":
            n_events = max(0, n_events // 3)
        elif status == "Inactive":
            n_events = max(0, int(n_events * 0.5))

        days_since_reg = (now - reg_date).days
        if days_since_reg <= 0:
            days_since_reg = 1

        session_counter = 0
        current_session = None
        last_ts = None

        for _ in range(n_events):
            event_id += 1
            evt = weighted_choice(EVENT_TYPES, EVENT_WEIGHTS, rng)

            # Random timestamp between registration and now
            offset_days = rng.uniform(0, days_since_reg)

            # Churned users: concentrate events early
            if status == "Churned":
                offset_days = rng.uniform(0, min(days_since_reg, 60))

            ts = reg_date + timedelta(days=offset_days,
                                      hours=rng.randint(6, 23),
                                      minutes=rng.randint(0, 59),
                                      seconds=rng.randint(0, 59))

            # Session logic: new session if gap > 30 min
            if last_ts is None or (ts - last_ts).total_seconds() > 1800:
                session_counter += 1
                current_session = hashlib.md5(
                    f"{user_id}-{session_counter}".encode()
                ).hexdigest()[:16]
            last_ts = ts

            events.append((event_id, user_id, evt, ts.strftime("%Y-%m-%d %H:%M:%S"), current_session))

    return events


def generate_orders(rng, users, now):
    """Generate ~12,000 orders."""
    orders = []
    order_id = 0

    # Only some users make purchases; weighted by type
    buyer_pool = []
    for u in users:
        uid, _, _, _, _, _, _, _, _, reg_str, _, utype, status, *_ = u
        if status == "Churned" and rng.random() > 0.3:
            continue
        weight = {"Free": 0.2, "Premium": 0.6, "Enterprise": 0.9}.get(utype, 0.2)
        if rng.random() < weight:
            buyer_pool.append(u)

    rng.shuffle(buyer_pool)

    orders_remaining = TARGET_ORDERS
    while orders_remaining > 0 and buyer_pool:
        for u in buyer_pool:
            if orders_remaining <= 0:
                break
            uid = u[0]
            reg_date = datetime.strptime(u[9], "%Y-%m-%d")
            days_since = (now - reg_date).days
            if days_since <= 0:
                days_since = 1

            # Number of orders for this user
            n = rng.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3], k=1)[0]
            n = min(n, orders_remaining)

            for _ in range(n):
                order_id += 1
                offset = rng.randint(0, days_since)
                odate = (reg_date + timedelta(days=offset)).strftime("%Y-%m-%d")

                # Lognormal amount centered around $45
                amount = round(rng.lognormvariate(math.log(45), 0.7), 2)
                amount = max(5.0, min(amount, 500.0))

                items = rng.randint(1, 6)
                cat = rng.choice(CATEGORIES)

                orders.append((order_id, uid, odate, amount, items, cat))
                orders_remaining -= 1

            if orders_remaining <= 0:
                break
        break  # one pass through buyer pool is enough

    return orders


def generate_campaigns(rng, users, now):
    """Generate ~30,000 campaign interactions."""
    interactions = []
    interactions_remaining = TARGET_CAMPAIGNS

    # Subset of users who interact with campaigns
    eligible = [u for u in users if u[12] != "Churned" or rng.random() < 0.2]
    rng.shuffle(eligible)

    campaign_ids = list(range(1, len(CAMPAIGN_NAMES) + 1))

    while interactions_remaining > 0:
        for u in eligible:
            if interactions_remaining <= 0:
                break
            uid = u[0]
            reg_date = datetime.strptime(u[9], "%Y-%m-%d")
            days_since = (now - reg_date).days
            if days_since <= 0:
                days_since = 1

            n = rng.choices([0, 1, 2, 3, 4], weights=[40, 30, 15, 10, 5], k=1)[0]
            n = min(n, interactions_remaining)

            for _ in range(n):
                cid = rng.choice(campaign_ids)
                cname = CAMPAIGN_NAMES[cid - 1]
                ctype = rng.choice(CAMPAIGN_TYPES)
                itype = weighted_choice(INTERACTION_TYPES, INTERACTION_WEIGHTS, rng)

                offset = rng.randint(0, days_since)
                ts = (reg_date + timedelta(days=offset,
                                           hours=rng.randint(7, 22),
                                           minutes=rng.randint(0, 59))).strftime("%Y-%m-%d %H:%M:%S")

                interactions.append((uid, cid, cname, ctype, itype, ts))
                interactions_remaining -= 1

            if interactions_remaining <= 0:
                break
        break

    return interactions


def build_database():
    """Main entry point: build demo.db."""
    if os.path.exists(DEMO_DB):
        os.remove(DEMO_DB)

    rng = random.Random(SEED)
    now = datetime(2026, 3, 25)

    print("Generating users...")
    users = generate_users(rng, now)

    print("Generating events...")
    events = generate_events(rng, users, now)

    print("Generating orders...")
    orders = generate_orders(rng, users, now)

    print("Generating campaign interactions...")
    campaigns = generate_campaigns(rng, users, now)

    print(f"Writing to {DEMO_DB}...")
    conn = sqlite3.connect(DEMO_DB)
    c = conn.cursor()

    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=OFF")

    c.executescript("""
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            city TEXT,
            state TEXT,
            region TEXT,
            country TEXT DEFAULT 'US',
            registration_date TEXT,
            acquisition_source TEXT,
            user_type TEXT,
            account_status TEXT,
            email_verified INTEGER DEFAULT 0,
            profile_completed INTEGER DEFAULT 0,
            account_verified INTEGER DEFAULT 0,
            platform TEXT,
            marketing_email_consent INTEGER DEFAULT 0,
            marketing_push_consent INTEGER DEFAULT 0,
            analytics_consent INTEGER DEFAULT 0,
            third_party_consent INTEGER DEFAULT 0
        );

        CREATE TABLE events (
            event_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            event_name TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            session_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            total_amount REAL,
            item_count INTEGER,
            category TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        CREATE TABLE campaign_interactions (
            rowid INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            campaign_id INTEGER,
            campaign_name TEXT,
            campaign_type TEXT,
            interaction_type TEXT,
            timestamp TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );
    """)

    print(f"  Inserting {len(users)} users...")
    c.executemany(
        "INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        users,
    )

    print(f"  Inserting {len(events)} events...")
    c.executemany("INSERT INTO events VALUES (?,?,?,?,?)", events)

    print(f"  Inserting {len(orders)} orders...")
    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", orders)

    print(f"  Inserting {len(campaigns)} campaign interactions...")
    c.executemany(
        "INSERT INTO campaign_interactions (user_id, campaign_id, campaign_name, campaign_type, interaction_type, timestamp) VALUES (?,?,?,?,?,?)",
        campaigns,
    )

    # Create indexes
    print("  Creating indexes...")
    c.executescript("""
        CREATE INDEX idx_events_user ON events(user_id);
        CREATE INDEX idx_events_name ON events(event_name);
        CREATE INDEX idx_events_ts ON events(timestamp);
        CREATE INDEX idx_orders_user ON orders(user_id);
        CREATE INDEX idx_orders_date ON orders(order_date);
        CREATE INDEX idx_orders_cat ON orders(category);
        CREATE INDEX idx_camp_user ON campaign_interactions(user_id);
        CREATE INDEX idx_camp_type ON campaign_interactions(campaign_type);
        CREATE INDEX idx_users_region ON users(region);
        CREATE INDEX idx_users_status ON users(account_status);
        CREATE INDEX idx_users_type ON users(user_type);
    """)

    conn.commit()
    conn.close()

    print(f"Done! {DEMO_DB}")
    print(f"  Users:      {len(users):,}")
    print(f"  Events:     {len(events):,}")
    print(f"  Orders:     {len(orders):,}")
    print(f"  Campaigns:  {len(campaigns):,}")


if __name__ == "__main__":
    build_database()
