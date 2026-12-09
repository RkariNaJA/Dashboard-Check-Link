"""Requests related to you: the top bar's button and its page.

The requests are MOCK DATA for now (task_tracker.py, the Digital Hub's
Task Tracker snapshot). "You" are a department plus, optionally, your
name on requests, kept in cookies until AD can say who is signed in.
"""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import i18n
import task_tracker


@pytest.fixture
def client(temp_db):
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def ids_on(page):
    return [int(n) for n in re.findall(r'class="meta">#(\d+)', page)]


# ------------------------------------------------------------- the data

def test_the_mock_snapshot_is_the_hubs():
    assert len(task_tracker.TASKS) == 127
    first = task_tracker.TASKS[0]
    assert (first["id"], first["dept"], first["requester"], first["status_label"]) == (
        522, "prod", "K.Soun", "Wait Summary")


def test_yours_to_act_on_come_first_then_maybe_then_the_central_teams():
    tasks = task_tracker.requests_for("prod")

    flags = [t["flag"] for t in tasks]
    assert flags == sorted(flags, key=task_tracker.FLAG_ORDER.get)
    assert tasks[0]["id"] == 317                      # Test Success: your turn
    assert all(t["dept"] == "prod" for t in tasks)


def test_your_name_adds_requests_you_raised_in_other_departments():
    mine = task_tracker.requests_for("hr", "k.soun")

    assert {519, 510, 503} <= {t["id"] for t in mine}  # B2B requests by K.Soun
    assert any(t["dept"] == "hr" for t in mine)


# --------------------------------------------------------- the sidebar

def test_the_link_sits_in_the_sidebar_on_every_page(client):
    for url in ("/", "/new-system", "/requests", "/go/no-such-link"):
        page = client.get(url).get_data(as_text=True)
        side = page[page.index('<aside class="side"'):page.index("</aside>")]

        assert 'href="/requests"' in side
        assert "Requests related to you" in side


def request_button(client):
    side = client.get("/").get_data(as_text=True).split("</aside>")[0]
    start = side.index('href="/requests"')
    return side[start:side.index("</a>", start)]


def test_the_badge_counts_what_waits_on_you(client):
    assert '<span class="menu-badge">1</span>' in request_button(client)  # #317 for Production


# ------------------------------------------------------------- the page

def test_the_page_shows_the_hub_panel_for_production_by_default(client):
    page = client.get("/requests").get_data(as_text=True)

    assert "<h1>Requests related to you</h1>" in page
    assert '<option value="prod" selected>Production</option>' in page
    assert "1 need your input" in page and "6 may need your input" in page
    assert ids_on(page)[0] == 317
    assert "Your input needed" in page
    assert "Team testing passed. Your turn to test and confirm." in page
    assert page.count('<i class="done">') >= 3          # #317 is at Test
    assert "Task Tracker snapshot, 4 Dec 2026" in page


def test_six_at_first_then_show_all(client):
    total = len(task_tracker.requests_for("prod"))

    page = client.get("/requests").get_data(as_text=True)
    assert len(ids_on(page)) == 6
    assert f"Show all {total} requests" in page

    page = client.get("/requests?all=1").get_data(as_text=True)
    assert len(ids_on(page)) == total
    assert "Show fewer" in page


def test_the_choice_is_remembered_for_the_page_and_the_badge(client):
    client.get("/requests?dept=hr&name=")

    page = client.get("/requests").get_data(as_text=True)
    assert '<option value="hr" selected>HR</option>' in page
    assert set(ids_on(page)) <= {t["id"] for t in task_tracker.requests_for("hr")}
    assert 'menu-badge' not in request_button(client)     # none wait on HR


def test_a_department_with_nothing_says_so(client):
    page = client.get("/requests?dept=ga").get_data(as_text=True)

    assert "No open requests for General Affairs in the snapshot." in page
    assert ids_on(page) == []


def test_what_is_typed_in_is_cleaned(client):
    page = client.get("/requests", query_string={
        "dept": "<script>", "name": "  K.Soun  " + "x" * 100}).get_data(as_text=True)

    assert '<option value="prod" selected>' in page      # unknown -> Production
    assert "<script>" not in page.split("</header>", 1)[1].split("<script")[0]
    assert re.search(r'name="name" value="K\.Soun x{53}"', page)  # 60 chars


def test_a_thai_name_survives_the_cookie(client):
    client.get("/requests", query_string={"dept": "pom", "name": "เบียร์"})

    page = client.get("/requests").get_data(as_text=True)
    assert 'value="เบียร์"' in page
    assert 280 in ids_on(client.get("/requests?all=1").get_data(as_text=True))


def test_the_page_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    page = client.get("/requests").get_data(as_text=True)

    assert "คำขอที่เกี่ยวข้องกับคุณ" in page
    assert "ต้องการข้อมูลจากคุณ" in page
    assert "Carton outline tracking page" in page       # titles stay as recorded
