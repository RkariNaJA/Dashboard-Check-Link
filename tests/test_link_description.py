"""Each app's card, laid out as on the Digital Hub.

Description, owner, departments, stage, site, similar tool and where it
opens are columns in data.db. The card shows them as the Hub does; owner
is only searched, and health is left to the band at the top.
"""
import os
import re
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import db


@pytest.fixture
def client(temp_db, monkeypatch):
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def add_bom(temp_db, description="", owner=""):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url, description, owner) "
                     "VALUES ('BOM Query', 'bom-query', 'http://x/', ?, ?)",
                     (description, owner))


# ----------------------------------------------------------------- storage

def test_init_db_adds_description_and_owner_to_an_old_database(tmp_path,
                                                                monkeypatch):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:
        conn.execute("""CREATE TABLE links (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            group_name TEXT NOT NULL DEFAULT '')""")
        conn.execute("INSERT INTO links (name, slug, url) "
                     "VALUES ('Old', 'old', 'http://x/')")
    monkeypatch.setattr(db, "DB_PATH", str(path))

    db.init_db()
    db.init_db()   # running it again on every start must be harmless

    with db.get_conn() as conn:
        link = conn.execute("SELECT * FROM links").fetchone()
    assert link["name"] == "Old"              # existing links are kept
    assert link["description"] == ""
    assert link["owner"] == ""


# --------------------------------------------------------------- dashboard

def test_the_dashboard_shows_them_and_searches_them(client, temp_db):
    add_bom(temp_db, "Look up BOM details by style", "IT - Chayodom")

    page = client.get("/").get_data(as_text=True)

    assert "Look up BOM details by style" in page
    words = re.findall(r'data-search="([^"]*)"', page)
    assert any("look up bom details by style" in w and "it - chayodom" in w
               for w in words)


def test_a_link_with_neither_shows_no_empty_labels(client, temp_db):
    add_bom(temp_db)

    page = client.get("/").get_data(as_text=True)

    assert 'class="app-desc' not in page
    assert 'class="app-dept' not in page
    assert 'class="app-sim' not in page
    assert 'class="pill' not in page


# -------------------------------------------- the Digital Hub card's fields

def add_hub_system(temp_db, **fields):
    row = {"name": "Sewing Line Dashboard", "slug": "sewing-line",
           "url": "http://x/", "group_name": "Production floor",
           "link_type": "dashboard",
           "description": "Efficiency and output for every line.",
           "departments": "prod,ie", "stage": "S4", "scope": "all",
           "similar_to": "%EFF (HIT VN)"}
    row.update(fields)
    with temp_db.get_conn() as conn:
        conn.execute(f"INSERT INTO links ({', '.join(row)}) "
                     f"VALUES ({', '.join('?' * len(row))})", list(row.values()))


def card(page):
    return page[page.index('id="app-results"'):]


def test_the_card_shows_what_the_hub_card_shows(client, temp_db):
    add_hub_system(temp_db)

    page = card(client.get("/").get_data(as_text=True))

    assert 'class="app-name">Sewing Line Dashboard<' in page
    assert "Efficiency and output for every line." in page
    assert "Production, GE / IE / Lean" in page
    assert 'class="pill stage-S4">S4 Central build<' in page
    assert ">All sites<" in page
    assert "Similar tool: %EFF (HIT VN)" in page
    assert 'href="/go/sewing-line"' in page and "Open system" in page


def test_the_card_shows_no_clicks_or_response_time(client, temp_db):
    add_hub_system(temp_db)
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO checks (link_id, checked_at, ok, response_ms) "
                     "VALUES (1, '2026-12-04 10:30:00', 1, 120)")

    page = card(client.get("/").get_data(as_text=True))

    for gone in ("app-figs", "app-spark", "short-link", "http://x/", "120"):
        assert gone not in page


def add_check(temp_db, ok, status_code=None, error=None):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO checks (link_id, checked_at, ok, status_code, error) "
                     "VALUES (1, '2026-12-04 10:30:00', ?, ?, ?)", (ok, status_code, error))


def test_a_down_systems_card_has_a_red_header_with_the_word_down(client, temp_db):
    add_hub_system(temp_db)
    add_check(temp_db, 0, error="ConnectTimeout")

    for url in ("/?group=Production+floor", "/"):        # the open area, and results
        page = client.get(url).get_data(as_text=True)
        assert '<article class="app is-down"' in page
        assert re.search(r'class="app-down"><span class="dot"></span>Down · ConnectTimeout</span>', page)


def test_the_down_marker_gives_the_http_code_when_there_is_one(client, temp_db):
    add_hub_system(temp_db)
    add_check(temp_db, 0, status_code=503)

    assert "Down · 503</span>" in client.get("/").get_data(as_text=True)


@pytest.mark.parametrize("state", ["up", "not checked yet", "paused"])
def test_only_a_down_system_is_marked(client, temp_db, state):
    add_hub_system(temp_db, enabled=0 if state == "paused" else 1)
    if state == "up":
        add_check(temp_db, 1, status_code=200)
    if state == "paused":
        add_check(temp_db, 0, error="Timeout")             # an old failure, now paused

    page = client.get("/").get_data(as_text=True)

    assert "is-down" not in page
    assert 'class="app-down"' not in page


def test_a_platform_page_says_where_it_opens(client, temp_db):
    add_hub_system(temp_db, host_system="Hitech Platform")

    assert "Open in Hitech Platform" in client.get("/").get_data(as_text=True)


def test_all_departments_proposed_and_a_pending_description(client, temp_db):
    add_hub_system(temp_db, departments="*", proposed=1, stage="LL",
                   scope="vn", description="Sewing line.",
                   description_pending=1)

    page = card(client.get("/").get_data(as_text=True))

    assert "All departments" in page
    assert "Proposed for other plants" in page
    assert ">Local live, not handed over<" in page
    assert ">HIT VN<" in page
    assert "Sewing line. Description to be added by the owner." in page


def test_a_system_with_no_link_says_so_and_is_not_a_short_link(client, temp_db):
    add_hub_system(temp_db, url="", enabled=0)

    page = card(client.get("/").get_data(as_text=True))

    assert "Link not listed yet." in page
    assert "/go/sewing-line" not in page
    assert client.get("/go/sewing-line").status_code == 404


def test_the_health_check_skips_a_system_with_no_link(temp_db, monkeypatch):
    import collector
    add_hub_system(temp_db, url="")
    pinged = []
    monkeypatch.setattr(collector, "check_one_link",
                        lambda *args: pinged.append(args))

    collector.run_health_checks(1, False)

    assert pinged == []


def test_the_card_speaks_the_chosen_language(client, temp_db):
    add_hub_system(temp_db, departments="*", stage="PL")
    client.set_cookie("lang", "th")

    page = card(client.get("/").get_data(as_text=True))

    assert "ทุกแผนก" in page                       # All departments
    assert "วางแผน ยังไม่ลงทะเบียน" in page          # Planned, not registered
    assert "ทุกโรงงาน" in page                      # All sites
    assert "หน้างานผลิต" in page                    # the area, as a group
