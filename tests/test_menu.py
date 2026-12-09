"""The menu: a sidebar on the left with Dashboard, Favorites, Requests
related to you, Your Systems and How to build, in three sections, then the
language picker and who is signed in at its foot."""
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


def sidebar(client, url="/"):
    page = client.get(url).get_data(as_text=True)
    return page[page.index('<aside class="side"'):page.index("</aside>")]


def links(side):
    """(href, lit) for each link in the sidebar's menu, in order."""
    nav = side[side.index('id="main-menu"'):side.index("</nav>")]
    return [(href, "active" in cls)
            for href, cls in re.findall(r'<a href="([^"]+)"[^>]*?class="([^"]*)"', nav)]


def test_the_sidebar_holds_all_five_in_three_sections(client):
    side = sidebar(client)

    assert [href for href, _ in links(side)] == [
        "/", "/?fav=1", "/requests", "/your-systems", "/new-system"]
    labels = re.findall(r'<p class="side-label">([^<]+)</p>', side)
    assert labels == ["Apps", "For you", "Guide"]
    assert side.index(">Apps<") < side.index('href="/?fav=1"') < side.index(">For you<") \
        < side.index('href="/requests"') < side.index(">Guide<") < side.index('href="/new-system"')


def test_the_sidebar_is_on_every_page(client):
    for url in ("/", "/new-system", "/requests", "/your-systems", "/go/no-such-link"):
        assert 'id="main-menu"' in sidebar(client, url), url


def test_the_old_dropdown_and_top_bar_are_gone(client):
    page = client.get("/").get_data(as_text=True)

    assert "<details" not in page
    assert 'class="topbar"' not in page


def test_the_count_sits_on_requests_related_to_you(client):
    side = sidebar(client)
    start = side.index('href="/requests"')

    assert '<span class="menu-badge">1</span>' in side[start:side.index("</a>", start)]


@pytest.mark.parametrize("url, lit", [("/", "/"), ("/?group=Quality", "/"),
                                      ("/?fav=1", "/?fav=1"),
                                      ("/requests", "/requests"),
                                      ("/your-systems", "/your-systems"),
                                      ("/new-system", "/new-system"),
                                      ("/go/no-such-link", None)])
def test_only_the_page_you_are_on_is_lit(client, url, lit):
    side = sidebar(client, url)

    assert [href for href, on in links(side) if on] == ([lit] if lit else [])
    assert side.count('aria-current="page"') == (1 if lit else 0)


def test_both_menu_buttons_open_the_same_sidebar(client):
    page = client.get("/").get_data(as_text=True)
    buttons = re.findall(r'<button type="button" class="side-toggle"[^>]*>', page)

    assert len(buttons) == 2       # in the sidebar, and on a phone's top bar
    for b in buttons:
        assert 'aria-controls="side"' in b and 'aria-label="Menu"' in b


def test_the_sidebar_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")
    side = sidebar(client)

    assert 'aria-label="เมนู"' in side
    assert ">สำหรับคุณ<" in side and ">คู่มือ<" in side


# ------------------------------------------- the signed-in name (mockup)

def test_the_name_comes_last_after_the_language_picker(client):
    for url in ("/", "/new-system", "/requests", "/your-systems", "/go/no-such-link"):
        side = sidebar(client, url)

        nav_end, lang, user = (side.index("</nav>"), side.index('class="lang-form"'),
                               side.index('class="nav-user"'))
        assert nav_end < lang < user, url


def test_it_shows_the_mockup_name_and_its_initials(client):
    side = sidebar(client)
    user = side[side.index('class="nav-user"'):]

    assert app_module.current_user_name() == "Chayodom K."
    assert '<span class="nav-user-badge" aria-hidden="true">CK</span>' in user
    assert '>Chayodom K.</span>' in user
    assert '<span class="sr-only">Signed in as Chayodom K.</span>' in user


def test_no_name_hides_it(client, monkeypatch):
    monkeypatch.setattr(app_module, "MOCK_USER_NAME", "")

    assert 'class="nav-user"' not in sidebar(client)


@pytest.mark.parametrize("name, letters", [("Chayodom K.", "CK"), ("somchai", "S"),
                                           ("Nguyen Van An", "NV"), ("", "")])
def test_initials(name, letters):
    assert app_module.initials(name) == letters


def test_the_name_label_speaks_the_chosen_language(client):
    client.set_cookie(i18n.COOKIE, "th")

    assert "เข้าสู่ระบบในชื่อ Chayodom K." in sidebar(client)
