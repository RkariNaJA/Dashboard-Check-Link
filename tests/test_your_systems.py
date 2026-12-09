"""Your Systems: a page of the systems someone works in, as cards.

For now it is a DEMO list, the same for everyone, from [your_systems]
slugs in config.ini (Hitech Platform, Task Tracker). Later the list will
come from AD. The top bar's Menu links to it.
"""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import i18n


@pytest.fixture
def client(temp_db):
    app_module.app.config["TESTING"] = True
    with temp_db.get_conn() as conn:
        conn.executemany(
            "INSERT INTO links (name, slug, url, enabled, group_name, description) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [("Hitech Platform", "hitech-platform", "https://platform.example/", 1,
              "Core systems", "Central business platform."),
             ("Task Tracker", "task-tracker", "http://tracker.example/", 1,
              "Requests and support", "Ask for new work or a change."),
             ("Wisdom MES", "wisdom-mes", "", 0, "Core systems", "Orders and BOM.")])
    return app_module.app.test_client()


def names(page):
    return re.findall(r'class="app-name">([^<]+)<', page)


def test_the_shipped_config_lists_hitech_platform_and_task_tracker():
    assert app_module.YOUR_SYSTEM_SLUGS == ["hitech-platform", "task-tracker"]


def test_the_page_shows_the_demo_systems_as_cards_in_order(client):
    page = client.get("/your-systems").get_data(as_text=True)

    assert "<h1>Your Systems</h1>" in page
    assert "A demo list for now, the same for everyone." in page
    assert names(page) == ["Hitech Platform", "Task Tracker"]
    assert "Central business platform." in page          # the full card
    assert 'href="/go/task-tracker"' in page             # opened through its short link
    assert "2 apps" in page


def test_the_list_follows_the_config_and_skips_unknown_slugs(client, monkeypatch):
    monkeypatch.setattr(app_module, "YOUR_SYSTEM_SLUGS",
                        ["task-tracker", "no-such-slug", "wisdom-mes", "hitech-platform"])

    page = client.get("/your-systems").get_data(as_text=True)

    assert names(page) == ["Task Tracker", "Wisdom MES", "Hitech Platform"]
    assert "Link not listed yet." in page                # Wisdom MES has no link


def test_a_down_system_is_red_and_comes_first(client, temp_db):
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO checks (link_id, checked_at, ok, error) "
                     "VALUES (2, '2026-12-04 10:30:00', 0, 'ConnectionError')")

    page = client.get("/your-systems").get_data(as_text=True)

    assert names(page) == ["Task Tracker", "Hitech Platform"]
    assert '<article class="app is-down"' in page
    assert "Down · ConnectionError" in page


def test_the_stars_work_here_too(client):
    page = client.get("/your-systems").get_data(as_text=True)

    assert 'data-fav="1"' in page and 'data-fav="2"' in page
    assert "dashboard.js" in page and "var T = " in page


def test_nothing_listed_says_so(client, monkeypatch):
    monkeypatch.setattr(app_module, "YOUR_SYSTEM_SLUGS", ["no-such-slug"])

    page = client.get("/your-systems").get_data(as_text=True)

    assert "No systems are listed yet." in page
    assert names(page) == []


def test_the_menu_links_to_the_page_and_lights_up_there(client):
    def menu(url):
        page = client.get(url).get_data(as_text=True)
        return page[page.index('id="main-menu"'):page.index("</nav>", page.index('id="main-menu"'))]

    assert 'href="/your-systems"' in menu("/")
    assert 'href="/go/hitech-platform"' not in menu("/")  # no longer a list in the Menu
    assert not re.search(r'href="/your-systems" class="active"', menu("/"))
    assert re.search(r'href="/your-systems" class="active"', menu("/your-systems"))


def test_the_page_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    page = client.get("/your-systems").get_data(as_text=True)

    assert "ระบบของคุณ" in page
    assert "รายการตัวอย่างในตอนนี้" in page
    assert "Hitech Platform" in page                      # names stay as recorded


# ------------------------------------------------- search and Type filter

def test_the_page_has_a_search_bar_and_only_the_type_filter(client):
    page = client.get("/your-systems").get_data(as_text=True)
    row = page[page.index('class="finder-row'):page.index('id="fpanel"')]

    assert 'class="finder-row one-filter"' in page
    assert 'id="app-search"' in row
    assert re.findall(r'<select data-f="(\w+)"', row) == ["type"]
    assert 'id="fclear"' in page


def test_the_cards_are_always_shown_and_carry_what_is_filtered_on(client):
    page = client.get("/your-systems").get_data(as_text=True)

    assert 'class="app-results is-static your-systems" id="app-results"' in page
    assert re.search(r'data-type="system" data-group="Core systems"', page)
    words = re.findall(r'data-search="([^"]*)"', page)
    assert any("task tracker" in w for w in words)


def test_a_type_in_the_url_is_already_picked(client):
    page = client.get("/your-systems?type=dashboard").get_data(as_text=True)

    assert '<option value="dashboard" selected>' in page
