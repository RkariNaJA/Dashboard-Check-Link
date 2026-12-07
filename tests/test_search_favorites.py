"""Search bar, the star on each app, and the Favorites button.

Favorites live in each person's browser (localStorage), so the server's
part is only to render what the page script needs: a star per app, every
app in the results grid whichever group is open, and the words to search.
"""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module


@pytest.fixture
def client(temp_db, monkeypatch):
    app_module.app.config["TESTING"] = True
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url, group_name) "
                     "VALUES ('BOM Query Web', 'bom-query', 'http://192.0.2.1/', 'Mer Team')")
        conn.execute("INSERT INTO links (name, slug, url, group_name) "
                     "VALUES ('HR Form', 'hr-form', 'http://192.0.2.2/', '')")
    return app_module.app.test_client()


def ids_of(client):
    with app_module.db.get_conn() as conn:
        return [r["id"] for r in conn.execute("SELECT id FROM links ORDER BY id")]


def test_the_dashboard_has_a_search_bar(client):
    page = client.get("/").get_data(as_text=True)

    assert 'id="app-search"' in page
    assert 'type="search"' in page


def test_every_app_has_a_star_even_with_no_group_open(client):
    page = client.get("/").get_data(as_text=True)

    for link_id in ids_of(client):
        assert f'data-fav="{link_id}"' in page


def test_results_grid_holds_every_app_once(client):
    page = client.get("/").get_data(as_text=True)
    results = page[page.index('id="app-results"'):]

    assert results.count('<article class="app') == 2


def test_search_words_cover_name_short_name_group_and_type(client):
    page = client.get("/").get_data(as_text=True)

    words = re.findall(r'data-search="([^"]*)"', page)
    assert "bom query web bom-query mer team system system (transaction)" in words
    assert "hr form hr-form other system system (transaction)" in words  # no group = Other


def test_the_favorites_button_sits_in_the_top_bar_on_every_page(client):
    for url in ("/", "/?group=Quality", "/go/no-such-link"):
        page = client.get(url).get_data(as_text=True)
        topbar = page[page.index('class="topbar"'):page.index("</header>")]

        assert 'id="fav-toggle"' in topbar
        assert "/?fav=1" in topbar


def test_the_favorites_view_is_marked_active(client):
    page = client.get("/?fav=1").get_data(as_text=True)

    assert re.search(r'id="fav-toggle"[^>]*class="[^"]*\bactive\b', page)
