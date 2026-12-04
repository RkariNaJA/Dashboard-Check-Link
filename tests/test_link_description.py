"""Each link's description (what the app does) and owner (whom to call).

Both are optional, saved from the Manage forms, shown on the dashboard
and searchable.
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
    monkeypatch.setattr(app_module, "check_one_link", lambda *a: True)
    monkeypatch.setattr(app_module, "JOBS", {})
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def stored(temp_db, slug):
    with temp_db.get_conn() as conn:
        return conn.execute("SELECT * FROM links WHERE slug = ?",
                            (slug,)).fetchone()


def add_bom(client, **extra):
    client.post("/links/add", data={"name": "BOM Query", "url": "http://x/",
                                    **extra})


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


# ------------------------------------------------------------------- forms

def test_adding_a_link_saves_description_and_owner(client, temp_db):
    add_bom(client, description="  Look up BOM\n details by style  ",
            owner=" IT  - Chayodom ")

    link = stored(temp_db, "bom-query")
    assert link["description"] == "Look up BOM details by style"
    assert link["owner"] == "IT - Chayodom"


def test_both_are_optional(client, temp_db):
    add_bom(client)

    link = stored(temp_db, "bom-query")
    assert (link["description"], link["owner"]) == ("", "")


def test_overlong_text_is_cut_to_the_limit(client, temp_db):
    add_bom(client, description="x" * 1000, owner="y" * 1000)

    link = stored(temp_db, "bom-query")
    assert len(link["description"]) == app_module.MAX_DESCRIPTION_LEN
    assert len(link["owner"]) == app_module.MAX_OWNER_LEN


def test_editing_a_link_changes_description_and_owner(client, temp_db):
    add_bom(client, description="Old text", owner="Old owner")
    link_id = stored(temp_db, "bom-query")["id"]

    client.post(f"/links/{link_id}/edit",
                data={"name": "BOM Query", "url": "http://x/",
                      "slug": "bom-query", "description": "New text",
                      "owner": "Mer Team"})

    link = stored(temp_db, "bom-query")
    assert (link["description"], link["owner"]) == ("New text", "Mer Team")


def test_the_forms_have_both_fields(client, temp_db):
    add_bom(client, description="Look up BOM", owner="IT")
    link_id = stored(temp_db, "bom-query")["id"]

    manage = client.get("/manage").get_data(as_text=True)
    edit = client.get(f"/links/{link_id}/edit").get_data(as_text=True)

    for page in (manage, edit):
        assert 'name="description"' in page
        assert 'name="owner"' in page
    assert 'value="Look up BOM"' in edit
    assert 'value="IT"' in edit


# --------------------------------------------------------------- dashboard

def test_the_dashboard_shows_them_and_searches_them(client, temp_db):
    add_bom(client, description="Look up BOM details by style",
            owner="IT - Chayodom")

    page = client.get("/").get_data(as_text=True)

    assert "Look up BOM details by style" in page
    assert "IT - Chayodom" in page
    words = re.findall(r'data-search="([^"]*)"', page)
    assert any("look up bom details by style" in w and "it - chayodom" in w
               for w in words)


def test_a_link_with_neither_shows_no_empty_labels(client, temp_db):
    add_bom(client)

    page = client.get("/").get_data(as_text=True)

    assert 'class="app-desc' not in page
    assert ">Owner<" not in page
