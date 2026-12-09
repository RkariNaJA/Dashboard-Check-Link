"""The dashboard is view-only: it shows links, it does not change them.

Links are added to data.db by IT (see the developer guide). The page has
no Manage links, no Start / Restart, no Check now and no pop-up; clicking
an app opens it through its counted /go/ short link.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module


@pytest.fixture
def client(temp_db, monkeypatch):
    app_module.app.config["TESTING"] = True
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url) "
                     "VALUES ('BOM Query Web', 'bom-query', 'http://192.0.2.1/')")
    return app_module.app.test_client()


# ------------------------------------------------------------ view-only

@pytest.mark.parametrize("method, url", [
    ("GET", "/manage"),
    ("POST", "/links/add"),
    ("GET", "/links/1/edit"),
    ("POST", "/links/1/toggle"),
    ("POST", "/links/1/delete"),
    ("POST", "/links/1/start"),
    ("POST", "/links/1/restart"),
    ("POST", "/services/start-all"),
    ("POST", "/refresh"),
    # the Jobs view, its job page and the endpoint jobs reported to
    ("GET", "/jobs/excel-bom-compare"),
    ("POST", "/jobs/excel-bom-compare/report"),
])
def test_the_pages_that_changed_things_are_gone(client, method, url):
    assert client.open(url, method=method).status_code == 404


def test_the_dashboard_offers_no_buttons_that_change_anything(client):
    page = client.get("/").get_data(as_text=True)

    for gone in ("Manage links", "Start all down", "Check now", ">Start<",
                 ">Restart<", "Edit link", 'method="post"'):
        assert gone not in page
    # the only pop-up left shows a group's apps; the edit dialogs are gone
    assert page.count("<dialog") == page.count('<dialog class="group-dialog"') == 1


def test_an_apps_name_opens_it_through_its_counted_short_link(client):
    page = client.get("/").get_data(as_text=True)

    assert 'class="app-open" href="/go/bom-query"' in page
    assert 'target="_blank" rel="noopener"' in page


def test_the_short_link_still_counts_and_forwards(client, temp_db):
    response = client.get("/go/bom-query")

    assert response.status_code == 302
    assert response.headers["Location"] == "http://192.0.2.1/"
    with temp_db.get_conn() as conn:
        assert conn.execute("SELECT SUM(hits) FROM daily_hits").fetchone()[0] == 1


def test_the_home_page_has_no_jobs_and_no_click_figures(client):
    page = client.get("/").get_data(as_text=True)

    for gone in ("view-toggle", "view=jobs", "Clicks today", "Clicks total"):
        assert gone not in page
    assert "Online" in page and "Down" in page      # the health figures stay


def test_the_dashboard_has_no_meta_refresh(client):
    # the page script reloads instead, so a search being typed is not lost
    assert 'http-equiv="refresh"' not in client.get("/").get_data(as_text=True)


# ------------------------------------------------------- config from .env

def test_config_fills_placeholders_from_env_file(tmp_path):
    (tmp_path / ".env").write_text("# note\nSERVER_IP=10.1.2.3\n",
                                   encoding="utf-8")
    (tmp_path / "config.ini").write_text(
        "[server]\nhost = ${SERVER_IP}\n"
        "other = ${NOT_SET_ANYWHERE}\n", encoding="utf-8")

    parsed = app_module.read_config(
        str(tmp_path / "config.ini"),
        app_module.load_env(str(tmp_path / ".env")))

    assert parsed.get("server", "host") == "10.1.2.3"
    assert parsed.get("server", "other") == "${NOT_SET_ANYWHERE}"
