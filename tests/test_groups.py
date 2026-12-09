"""Grouping the dashboard's app tiles by team."""
import os
import re
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import db
import groups


def row(name, group="", down=False):
    """Just enough of a dashboard row for group_rows."""
    return {"link": {"name": name, "group_name": group, "enabled": 1},
            "check": {"ok": 0 if down else 1}}


def names(result):
    return [(g["name"], [r["link"]["name"] for r in g["rows"]])
            for g in result]


# --------------------------------------------------------------- load_order

def order_from(text):
    import configparser
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(text)
    return groups.load_order(config)


def test_group_order_on_one_line_is_comma_separated():
    assert order_from("[dashboard]\ngroup_order = Mer Team,  ETC ,\n") == [
        "Mer Team", "ETC"]


def test_group_order_one_per_line_keeps_commas_inside_a_name():
    text = ("[dashboard]\ngroup_order = Core systems\n"
            "    Planning, orders and shipment\n    Quality\n")
    assert order_from(text) == ["Core systems",
                                "Planning, orders and shipment", "Quality"]


def test_the_shipped_config_lists_every_hub_area_in_order():
    assert app_module.GROUP_ORDER == list(app_module.AREA_GROUPS)


# --------------------------------------------------------------- group_rows

def test_groups_follow_the_configured_order():
    rows = [row("PO", "Purchase Team"), row("Forming", "Mer Team"),
            row("Mine", "My OWN")]

    result = groups.group_rows(rows, ["Mer Team", "Purchase Team",
                                      "ETC", "My OWN"])

    assert names(result) == [("Mer Team", ["Forming"]),
                             ("Purchase Team", ["PO"]),
                             ("My OWN", ["Mine"])]


def test_unlisted_groups_come_after_listed_ones_alphabetically():
    rows = [row("Z", "Zeta"), row("A", "Alpha"), row("M", "Mer Team")]

    result = groups.group_rows(rows, ["Mer Team"])

    assert [g["name"] for g in result] == ["Mer Team", "Alpha", "Zeta"]


def test_links_without_a_group_land_in_other_at_the_end():
    rows = [row("Loose"), row("Forming", "Mer Team")]

    result = groups.group_rows(rows, [])

    assert names(result) == [("Mer Team", ["Forming"]),
                             ("Other", ["Loose"])]


def test_group_names_match_ignoring_case_and_spaces():
    rows = [row("A", "mer team"), row("B", "  Mer Team ")]

    result = groups.group_rows(rows, ["Mer Team"])

    assert names(result) == [("Mer Team", ["A", "B"])]


def test_down_apps_come_first_inside_a_group_and_are_counted():
    rows = [row("Up", "Mer Team"), row("Broken", "Mer Team", down=True)]

    [group] = groups.group_rows(rows, [])

    assert [r["link"]["name"] for r in group["rows"]] == ["Broken", "Up"]
    assert group["down"] == 1


# ----------------------------------------------------------------- storage

def test_init_db_adds_the_group_column_to_an_old_database(tmp_path,
                                                          monkeypatch):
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
    db.init_db()   # running it again on every start must be harmless

    with db.get_conn() as conn:
        link = conn.execute("SELECT * FROM links").fetchone()
    assert link["group_name"] == ""


@pytest.fixture
def client(temp_db, monkeypatch):
    monkeypatch.setattr(app_module, "GROUP_ORDER", ["Mer Team", "ETC"])
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def two_groups(temp_db):
    with temp_db.get_conn() as conn:
        conn.executemany(
            "INSERT INTO links (name, slug, url, group_name) VALUES (?, ?, ?, ?)",
            [("BOM Query", "bom-query", "http://x/", "ETC"),
             ("Forming Box", "forming-box", "http://x/", "Mer Team")])


def tile_names(page):
    """Names on the group pop-up's app tiles - not the search/favorites
    results grid (every app, shown only while searching; see
    test_search_favorites.py)."""
    group_view = page.split('id="app-results"', 1)[0]
    return re.findall(r'class="app-name">([^<]+)<', group_view)


def group_dialog(page):
    """The group pop-up's opening tag."""
    return re.search(r'<dialog class="group-dialog"[^>]*>', page).group(0)


def test_the_landing_page_shows_only_the_group_boxes_in_order(client, temp_db):
    two_groups(temp_db)

    page = client.get("/").get_data(as_text=True)

    assert page.index(">Mer Team<") < page.index(">ETC<")
    assert tile_names(page) == []
    assert "data-open" not in group_dialog(page)


def test_each_group_box_links_to_its_group_and_opens_the_pop_up(client, temp_db):
    two_groups(temp_db)

    page = client.get("/?group=ETC").get_data(as_text=True)

    # the same link whether its group is open or not: the pop-up closes it
    boxes = re.findall(r'<a class="group-box[^"]*"\s+href="([^"]+)"\s+'
                       r'data-group="([^"]+)"[^>]*aria-haspopup="dialog"', page)
    assert boxes == [("/?group=Mer+Team", "Mer Team"), ("/?group=ETC", "ETC")]


def test_opening_a_group_fills_the_pop_up_with_only_its_apps(client, temp_db):
    two_groups(temp_db)

    page = client.get("/?group=mer team").get_data(as_text=True)

    assert tile_names(page) == ["Forming Box"]
    # named as configured, whatever the case in the URL, so the script
    # finds the box to return focus to
    assert 'data-open="Mer Team"' in group_dialog(page)
    assert '<h2 id="group-dialog-title">Mer Team</h2>' in page


def test_an_unknown_group_shows_the_landing_page(client, temp_db):
    two_groups(temp_db)

    response = client.get("/?group=Nope")

    assert response.status_code == 200
    assert tile_names(response.get_data(as_text=True)) == []


def group_box_status(page, name):
    """The status pill's words in one group box."""
    box = re.search(r'<a class="group-box[^"]*"[^>]*data-group="%s".*?</a>'
                    % re.escape(name), page, re.S).group(0)
    return re.search(r'<span class="status[^"]*"><span class="dot"></span>([^<]+)<',
                     box).group(1).strip()


def test_a_group_with_no_links_says_no_link_is_available(client, temp_db):
    # Mer Team: no app has a link; ETC: a link, but not checked yet
    with temp_db.get_conn() as conn:
        conn.executemany(
            "INSERT INTO links (name, slug, url, group_name) VALUES (?, ?, ?, ?)",
            [("Forming Box", "forming-box", "", "Mer Team"),
             ("BOM Query", "bom-query", "http://x/", "ETC")])

    page = client.get("/").get_data(as_text=True)

    assert group_box_status(page, "Mer Team") == "No link available yet"
    assert group_box_status(page, "ETC") == "Not checked yet"


def test_a_group_box_counts_its_online_apps():
    rows = [row("A", "Mer Team"), row("B", "Mer Team", down=True)]

    [group] = groups.group_rows(rows, [])

    assert (group["online"], group["down"]) == (1, 1)


def test_find_matches_a_group_ignoring_case():
    result = groups.group_rows([row("A", "Mer Team")], [])

    assert groups.find(result, " mer TEAM")["name"] == "Mer Team"
    assert groups.find(result, "Nope") is None
    assert groups.find(result, None) is None
