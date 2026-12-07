"""SQLite storage for the link dashboard."""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    slug        TEXT NOT NULL UNIQUE,   -- short-link name: /go/<slug>
    url         TEXT NOT NULL,          -- real destination; '' = not listed yet
    enabled     INTEGER NOT NULL DEFAULT 1,  -- 1 = health-checked and counted
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    group_name  TEXT NOT NULL DEFAULT '',  -- dashboard section; '' = Other
    description TEXT NOT NULL DEFAULT '',  -- what the app is for, in a sentence
    owner       TEXT NOT NULL DEFAULT '',  -- whom to call when it is down
    link_type   TEXT NOT NULL DEFAULT 'system',  -- system / dashboard / report
    -- the Digital Hub card's fields
    departments TEXT NOT NULL DEFAULT '',  -- 'prod,qc' codes, '*' = all
    stage       TEXT NOT NULL DEFAULT '',  -- S0-S5, PL (planned), LL (local live)
    scope       TEXT NOT NULL DEFAULT '',  -- all / 91 / ovs / vn
    similar_to  TEXT NOT NULL DEFAULT '',  -- 'QA Final Line Report (HIT VN)'
    host_system TEXT NOT NULL DEFAULT '',  -- 'Hitech Platform' when it opens there
    proposed    INTEGER NOT NULL DEFAULT 0,   -- proposed for other plants
    description_pending INTEGER NOT NULL DEFAULT 0  -- owner still to add it
);

-- One row per link / day / visitor IP (clicks counted by the /go redirect)
CREATE TABLE IF NOT EXISTS daily_hits (
    link_id  INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
    day      TEXT NOT NULL,            -- YYYY-MM-DD (local time)
    ip       TEXT NOT NULL,
    hits     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (link_id, day, ip)
);

CREATE TABLE IF NOT EXISTS checks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    link_id      INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
    checked_at   TEXT NOT NULL,        -- local time
    ok           INTEGER NOT NULL,
    status_code  INTEGER,
    response_ms  INTEGER,
    error        TEXT
);
CREATE INDEX IF NOT EXISTS idx_checks_link_time ON checks(link_id, checked_at);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        # A data.db made before these columns existed lacks them, and
        # CREATE TABLE IF NOT EXISTS will not add them. Add them in place so
        # the server keeps its links and click history.
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(links)")}
        added = {"group_name": "TEXT NOT NULL DEFAULT ''",
                 "description": "TEXT NOT NULL DEFAULT ''",
                 "owner": "TEXT NOT NULL DEFAULT ''",
                 "link_type": "TEXT NOT NULL DEFAULT 'system'",
                 "departments": "TEXT NOT NULL DEFAULT ''",
                 "stage": "TEXT NOT NULL DEFAULT ''",
                 "scope": "TEXT NOT NULL DEFAULT ''",
                 "similar_to": "TEXT NOT NULL DEFAULT ''",
                 "host_system": "TEXT NOT NULL DEFAULT ''",
                 "proposed": "INTEGER NOT NULL DEFAULT 0",
                 "description_pending": "INTEGER NOT NULL DEFAULT 0"}
        for column, spec in added.items():
            if column not in columns:
                conn.execute(f"ALTER TABLE links ADD COLUMN {column} {spec}")


def record_click(link_id, day, ip):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO daily_hits (link_id, day, ip, hits)
               VALUES (?, ?, ?, 1)
               ON CONFLICT(link_id, day, ip)
               DO UPDATE SET hits = hits + 1""",
            (link_id, day, ip),
        )


def seed_samples(port):
    """Insert 4 demo links when the database is empty (sample_mode only)."""
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM links").fetchone()[0]
        if count:
            return
        demo = [
            ("HR Request Form (demo)", "hr-form", f"http://127.0.0.1:{port}/",
             "Request leave, overtime and staff documents from HR.", "HR",
             "system"),
            ("IT Service Desk (demo)", "it-service-desk",
             f"http://127.0.0.1:{port}/manage",
             "Report a computer, printer or network problem to IT.", "IT",
             "system"),
            ("Report Portal (demo)", "report-portal",
             "http://127.0.0.1:9098/reports",
             "Daily production and shipment reports for managers.", "IT",
             "report"),
            ("Room Booking (demo)", "room-booking", f"http://127.0.0.1:{port}/",
             "", "", "system"),
        ]
        conn.executemany(
            "INSERT INTO links (name, slug, url, description, owner, "
            "link_type) VALUES (?, ?, ?, ?, ?, ?)", demo
        )
