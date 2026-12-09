"""How to build, in the top bar's Menu, and its page, "How a new system
gets built", copied from the Digital Hub."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
import i18n


@pytest.fixture
def client(temp_db):
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def sidebar(page):
    return page[page.index('<aside class="side"'):page.index("</aside>")]


def test_it_sits_in_the_menu_on_every_page(client):
    for url in ("/", "/new-system", "/go/no-such-link"):
        side = sidebar(client.get(url).get_data(as_text=True))
        menu = side[side.index('id="main-menu"'):side.index("</nav>")]

        assert 'href="/new-system"' in menu
        assert "How to build" in menu


def test_its_menu_item_is_marked_active_only_on_its_page(client):
    def active_link(url):
        side = sidebar(client.get(url).get_data(as_text=True))
        return side[side.index('href="/new-system"'):].split(">", 1)[0]

    assert "active" in active_link("/new-system")
    assert "active" not in active_link("/")


def test_the_page_shows_the_flow_and_all_six_stages(client):
    page = client.get("/new-system").get_data(as_text=True)

    assert "<h1>How a new system gets built</h1>" in page
    assert "Ideas and prototypes start at the factory." in page
    assert "<svg viewBox=\"0 0 1080 236\"" in page
    assert "Factory or department · test data only" in page
    assert "Already exists: use it" in page and "Planned: join as pilot" in page
    for code, name in [("S0", "Registered"), ("S1", "POC"),
                       ("S2", "Verified locally"), ("S3", "Handed over"),
                       ("S4", "Central build"), ("S5", "Production")]:
        assert f'<span class="code">{code}</span><b>{name}</b>' in page
    assert page.count('class="fd-gate"') == 5          # one label per arrow
    assert "supported through the IT Service Desk" in page


def test_the_page_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    page = client.get("/new-system").get_data(as_text=True)

    assert "ระบบใหม่ถูกสร้างอย่างไร" in page            # the title
    assert "ทีมกลาง · ข้อมูลจริง" in page               # a lane
    assert "<b>Central build</b>" in page              # stage names stay as recorded
