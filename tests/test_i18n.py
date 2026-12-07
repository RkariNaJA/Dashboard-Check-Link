"""The four-language switch: ไทย, English, Tiếng Việt, 中文.

Every on-screen string goes through _() in a template or tr() in app.py,
and i18n.TEXT holds its translations. The first tests read the templates
and app.py themselves, so a string added later without a translation
fails here instead of showing up in English on a Thai screen.
"""
import ast
import glob
import os
import re
import sys

import pytest
from jinja2 import Environment, nodes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app as app_module
import i18n


def strings_on_screen():
    """Every literal passed to _() in a template or tr() in app.py."""
    found = set()
    env = Environment()
    for path in glob.glob(os.path.join(ROOT, "templates", "*.html")):
        with open(path, encoding="utf-8") as f:
            tree = env.parse(f.read())
        for call in tree.find_all(nodes.Call):
            if (isinstance(call.node, nodes.Name) and call.node.name == "_"
                    and call.args and isinstance(call.args[0], nodes.Const)):
                found.add(call.args[0].value)
    with open(os.path.join(ROOT, "app.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for call in ast.walk(tree):
        if (isinstance(call, ast.Call) and getattr(call.func, "id", "") == "tr"
                and call.args and isinstance(call.args[0], ast.Constant)):
            found.add(call.args[0].value)
    found.update(app_module.TYPE_LABELS.values())
    # the Hub card's master lists, translated through tr(TABLE[code])
    found.update(app_module.AREA_GROUPS)
    found.update(app_module.STAGE_LABELS.values())
    found.update(app_module.SCOPE_LABELS.values())
    found.add("Other")
    return found


def placeholders(text):
    return sorted(re.findall(r"\{(\w+)\}", text))


# ------------------------------------------------------------ the table

def test_every_string_on_screen_has_a_translation():
    missing = sorted(s for s in strings_on_screen() if s not in i18n.TEXT)
    assert missing == []


@pytest.mark.parametrize("source", sorted(i18n.TEXT))
def test_each_translation_keeps_its_placeholders(source):
    row = i18n.TEXT[source]
    assert len(row) == 3 and all(row)
    for translated in row:
        assert placeholders(translated) == placeholders(source)


def test_no_translation_is_left_unused():
    unused = sorted(set(i18n.TEXT) - strings_on_screen())
    assert unused == []


def test_values_are_escaped_but_built_markup_is_not():
    out = i18n.markup("Contact: {owner}", "en", owner="<b>IT</b>")
    assert "&lt;b&gt;" in out


# ------------------------------------------------------- picking a language

@pytest.fixture
def client(temp_db, monkeypatch):
    app_module.app.config["TESTING"] = True
    with temp_db.get_conn() as conn:
        conn.execute("INSERT INTO links (name, slug, url) "
                     "VALUES ('BOM Query Web', 'bom', 'http://192.0.2.1/')")
    return app_module.app.test_client()


def test_english_is_the_default(client):
    page = client.get("/").get_data(as_text=True)

    assert '<html lang="en">' in page
    assert "<h1>HI-Tech Digital Hub</h1>" in page


def test_the_picker_stores_the_choice_and_goes_back(client):
    response = client.get("/lang?lang=th&next=/?group=Quality")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/?group=Quality")
    assert "lang=th" in response.headers["Set-Cookie"]


def test_the_picker_never_sends_you_off_the_site(client):
    for bad in ("//evil.example/", "http://evil.example/", "/\\evil.example"):
        response = client.get("/lang", query_string={"lang": "th", "next": bad})
        assert response.headers["Location"] in ("/", "http://localhost/")


def test_an_unknown_language_sets_no_cookie(client):
    response = client.get("/lang?lang=xx&next=/")

    assert "Set-Cookie" not in response.headers


@pytest.mark.parametrize("code, online", [
    ("th", "ออนไลน์"),
    ("vi", "Trực tuyến"),
    ("zh", "在线"),
])
def test_the_dashboard_speaks_the_chosen_language(client, code, online):
    client.set_cookie(i18n.COOKIE, code)

    page = client.get("/").get_data(as_text=True)

    assert f'<html lang="{code}">' in page
    assert "<h1>HI-Tech Digital Hub</h1>" in page   # a name: never translated
    assert online in page
    assert ">Dashboard<" not in page           # the nav is translated too
    assert "BOM Query Web" in page             # app names stay as typed


def test_the_browser_language_is_used_until_one_is_picked(client):
    page = client.get("/", headers={"Accept-Language": "vi-VN,vi;q=0.9"})

    assert '<html lang="vi">' in page.get_data(as_text=True)


def test_every_page_renders_in_every_language(client):
    for code in i18n.LANGS:
        client.set_cookie(i18n.COOKIE, code)
        for url in ("/", "/?group=Quality", "/new-system", "/requests", "/your-systems", "/go/no-such-link"):
            response = client.get(url)
            assert response.status_code in (200, 404), (code, url)
