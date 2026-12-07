"""Each link's Type, and the four filter dropdowns beside the search bar
(Type, Area, Stage, Department). Area is the Hub's name for the groups.

The filtering itself runs in the browser; the server's part is to store
the fields, to render every card with the data-type, data-group,
data-stage and data-depts the page script filters on, and to offer the
dropdowns' choices.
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


def two_links(temp_db, second_type="system"):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url, group_name, link_type) "
                     "VALUES ('Line Loading', 'line-loading', 'http://x/', "
                     "'Mer Team', 'dashboard')")
        conn.execute("INSERT INTO links (name, slug, url, link_type) "
                     "VALUES ('BOM', 'bom', 'http://x/', ?)", (second_type,))


def test_an_old_database_gets_the_column_and_every_link_is_a_system(
        tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:
        conn.execute("""CREATE TABLE links (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')))""")
        conn.execute("INSERT INTO links (name, slug, url) "
                     "VALUES ('Old', 'old', 'http://x/')")
    monkeypatch.setattr(db, "DB_PATH", str(path))

    db.init_db()
    db.init_db()

    with db.get_conn() as conn:
        assert conn.execute("SELECT link_type FROM links").fetchone()[0] == "system"


def test_a_new_link_is_a_system_unless_told_otherwise(temp_db):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url) VALUES ('A', 'a', 'http://x/')")
        assert conn.execute("SELECT link_type FROM links").fetchone()[0] == "system"


def test_tiles_carry_what_the_chips_filter_on(client, temp_db):
    two_links(temp_db)

    page = client.get("/").get_data(as_text=True)

    assert re.search(r'data-type="dashboard" data-group="Mer Team"', page)
    assert re.search(r'data-type="system" data-group="Other"', page)


def test_an_unknown_type_typed_into_the_database_shows_as_a_system(client, temp_db):
    two_links(temp_db, second_type="spreadsheet")

    page = client.get("/").get_data(as_text=True)

    assert 'data-type="spreadsheet"' not in page
    assert re.search(r'data-type="system" data-group="Other"', page)


def dropdown(page, key):
    start = page.index(f'<select data-f="{key}"')
    return page[start:page.index("</select>", start)]


def test_four_dropdowns_sit_beside_the_search_bar(client, temp_db):
    two_links(temp_db)

    page = client.get("/").get_data(as_text=True)
    row = page[page.index('class="finder-row"'):page.index('id="fpanel"')]

    assert 'id="app-search"' in row
    for key in ("type", "g", "stage", "dept"):
        assert f'<select data-f="{key}"' in row
        assert '<option value="">All</option>' in dropdown(page, key)
    assert 'class="chip' not in page                    # the old chip rows are gone
    labels = re.findall(r'<label class="filter"><span>([^<]+)</span>', row)
    assert labels == ["Type", "Area", "Stage", "Department"]
    for kind in app_module.LINK_TYPES:
        assert f'<option value="{kind}">' in dropdown(page, "type")
    assert '<option value="Mer Team">Mer Team</option>' in dropdown(page, "g")
    assert '<option value="Other">Other</option>' in dropdown(page, "g")
    assert 'id="fclear"' in page


def test_the_stage_dropdown_offers_only_stages_in_use_live_first(client, temp_db):
    with temp_db.get_conn() as conn:
        conn.executemany("INSERT INTO links (name, slug, url, stage) VALUES (?, ?, 'http://x/', ?)",
                         [("A", "a", "LL"), ("B", "b", "S5"), ("C", "c", "S1"), ("D", "d", "")])

    stage = dropdown(client.get("/").get_data(as_text=True), "stage")

    assert re.findall(r'<option value="(\w+)"', stage) == ["S5", "S1", "LL"]
    assert ">S5 Production<" in stage and ">Local live, not handed over<" in stage


def test_the_department_dropdown_lists_every_department(client, temp_db):
    two_links(temp_db)

    dept = dropdown(client.get("/").get_data(as_text=True), "dept")

    assert re.findall(r'<option value="(\w+)"', dept) == list(app_module.DEPARTMENTS)
    assert '<option value="qc">Quality (QC / QA)</option>' in dept


def test_cards_carry_their_stage_and_departments(client, temp_db):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url, stage, departments) "
                     "VALUES ('QC', 'qc', 'http://x/', 'S5', 'qc,prod')")
        conn.execute("INSERT INTO links (name, slug, url, stage, departments) "
                     "VALUES ('Desk', 'desk', 'http://x/', 'S5', '*')")

    page = client.get("/").get_data(as_text=True)

    assert 'data-stage="S5" data-depts="qc,prod"' in page
    assert 'data-stage="S5" data-depts="*"' in page     # every department


def test_a_filter_in_the_url_is_already_picked(client, temp_db):
    two_links(temp_db)

    page = client.get("/?type=dashboard&dept=qc").get_data(as_text=True)

    assert '<option value="dashboard" selected>' in dropdown(page, "type")
    assert '<option value="qc" selected>' in dropdown(page, "dept")
    assert " selected" not in dropdown(page, "g")


def test_a_tile_shows_its_type_and_the_search_words_include_it(client, temp_db):
    two_links(temp_db)

    page = client.get("/").get_data(as_text=True)

    assert 'class="type-tag type-dashboard"' in page
    words = re.findall(r'data-search="([^"]*)"', page)
    assert any("line loading" in w and "dashboard" in w for w in words)
