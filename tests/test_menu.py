"""The top bar's Menu: Requests related to you, Your Systems, Favorites and
How to build in one dropdown, instead of separate buttons."""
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
        conn.execute("INSERT INTO links (name, slug, url) VALUES "
                     "('Hitech Platform', 'hitech-platform', 'https://platform.example/')")
    return app_module.app.test_client()


def topbar(client, url="/"):
    page = client.get(url).get_data(as_text=True)
    return page[page.index('class="topbar"'):page.index("</header>")]


def summary(bar):
    return bar[bar.index("<summary"):bar.index("</summary>")]


def test_one_menu_holds_all_four_in_order(client):
    bar = topbar(client)
    menu = bar[bar.index('id="main-menu"'):bar.index("</details>")]

    assert bar.count("<details") == 1
    assert re.search(r"</svg>\s*Menu", summary(bar))
    order = [menu.index('href="/requests"'), menu.index('href="/your-systems"'),
             menu.index('id="fav-toggle"'), menu.index('href="/new-system"')]
    assert order == sorted(order)
    # nothing of the three is left outside the Menu
    outside = bar[:bar.index('id="main-menu"')] + bar[bar.index("</details>"):]
    for gone in ('href="/requests"', "fav-toggle", "Your Systems", 'href="/new-system"', "How to build"):
        assert gone not in outside


def test_the_menu_is_on_every_page(client):
    for url in ("/", "/new-system", "/requests", "/go/no-such-link"):
        assert 'id="main-menu"' in topbar(client, url)


def test_the_count_is_inside_the_menu_not_on_its_button(client):
    bar = topbar(client)

    assert "menu-badge" not in summary(bar)
    assert '<span class="menu-badge">1</span>' in bar   # on Requests related to you


@pytest.mark.parametrize("url, lit", [("/", False), ("/new-system", True),
                                      ("/requests", True), ("/your-systems", True),
                                      ("/?fav=1", True)])
def test_the_menu_button_is_lit_on_its_pages(client, url, lit):
    assert ('class="active"' in summary(topbar(client, url))) is lit


def test_the_menu_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    assert "เมนู" in summary(topbar(client))


# ------------------------------------------- the signed-in name (mockup)

def test_the_name_comes_last_after_the_language_picker(client):
    for url in ("/", "/new-system", "/requests", "/your-systems", "/go/no-such-link"):
        bar = topbar(client, url)

        dash, menu, lang, user, nav_end = (bar.index(">Dashboard</a>"), bar.index('id="main-menu"'),
                                           bar.index('class="lang-form"'), bar.index('class="nav-user"'),
                                           bar.index("</nav>"))
        assert dash < menu < lang < user < nav_end, url


def test_it_shows_the_mockup_name_and_its_initials(client):
    bar = topbar(client)
    user = bar[bar.index('class="nav-user"'):bar.index("</nav>")]

    assert app_module.current_user_name() == "Chayodom K."
    assert '<span class="nav-user-badge" aria-hidden="true">CK</span>' in user
    assert '>Chayodom K.</span>' in user
    assert '<span class="sr-only">Signed in as Chayodom K.</span>' in user


def test_no_name_hides_it(client, monkeypatch):
    monkeypatch.setattr(app_module, "MOCK_USER_NAME", "")

    assert 'class="nav-user"' not in topbar(client)


@pytest.mark.parametrize("name, letters", [("Chayodom K.", "CK"), ("somchai", "S"),
                                           ("Nguyen Van An", "NV"), ("", "")])
def test_initials(name, letters):
    assert app_module.initials(name) == letters


def test_the_name_label_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    assert "เข้าสู่ระบบในชื่อ Chayodom K." in topbar(client)
