"""Internal Link Dashboard - short redirect links + health checks."""
import configparser
import os
import re
from datetime import date, datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from flask import (Flask, g, has_app_context, redirect, render_template,
                   request)

import db
import groups
import i18n
import task_tracker
from collector import run_health_checks

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_VAR = re.compile(r"\$\{(\w+)\}")


def load_env(path):
    """Read KEY=value lines from a .env file (missing file = no values)."""
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def read_config(path, env):
    """Parse config.ini, filling ${NAME} from env (.env values, then OS)."""
    with open(path, encoding="utf-8") as f:
        text = f.read()

    def fill(match):
        name = match.group(1)
        value = env.get(name, os.environ.get(name))
        if value is None:
            print(f"[config] WARNING: ${{{name}}} is not set in .env")
            return match.group(0)
        return value

    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(ENV_VAR.sub(fill, text))
    return parser


config = read_config(os.path.join(BASE_DIR, "config.ini"),
                     load_env(os.path.join(BASE_DIR, ".env")))

CHECK_MIN = config.getint("health", "check_interval_minutes", fallback=5)
TIMEOUT_S = config.getint("health", "timeout_seconds", fallback=10)
SSL_VERIFY = config.getboolean("health", "ssl_verify", fallback=False)
SAMPLE_MODE = config.getboolean("app", "sample_mode", fallback=False)
HOST = config.get("server", "host", fallback="0.0.0.0")
PORT = config.getint("server", "port", fallback=8090)
GROUP_ORDER = groups.load_order(config)
MOCK_USER_NAME = " ".join(config.get("user", "mock_name", fallback="").split())[:60]
YOUR_SYSTEM_SLUGS = [s.strip() for s in
                     config.get("your_systems", "slugs", fallback="").split(",")
                     if s.strip()]

app = Flask(__name__)
app.secret_key = "internal-link-dashboard"

TREND_DAYS = 14

# What kind of page a link opens, for the tile's tag and the Type filter.
LINK_TYPES = ("system", "dashboard", "report")
TYPE_LABELS = {"system": "System (transaction)", "dashboard": "Dashboard",
               "report": "Report"}

# ---- the Digital Hub card's master lists ----------------------------
# Areas are the dashboard's groups. The English name is what is stored in
# group_name; it is translated on screen.
AREA_GROUPS = ("Core systems", "Requests and support", "Quality",
               "Production floor", "Planning, orders and shipment",
               "Materials and warehouse", "Machines and equipment",
               "People and skills", "Workplace and general affairs",
               "Engineering and improvement")
# Department names are master terms and stay in English, as on the Hub.
DEPARTMENTS = {"prod": "Production", "qc": "Quality (QC / QA)",
               "mer": "Merchandise", "pur": "Purchase", "pom": "POM",
               "plan": "Planning", "smp": "Sample Room", "wh": "Warehouse",
               "mnt": "Maintenance", "ie": "GE / IE / Lean", "hr": "HR",
               "ga": "General Affairs", "b2b": "B2B", "it": "Digital / IT"}
# Stage names S0-S5 are not translated, so every tool says the same word.
STAGES = {"S0": "S0 Registered", "S1": "S1 POC", "S2": "S2 Verified locally",
          "S3": "S3 Handed over", "S4": "S4 Central build",
          "S5": "S5 Production"}
STAGE_LABELS = {"PL": "Planned, not registered",
                "LL": "Local live, not handed over"}
# Order in the dashboard's Stage filter: live first, as on the Hub.
STAGE_FILTER_ORDER = ("S5", "S4", "S3", "S2", "S1", "S0", "LL", "PL")
SITE_SCOPES = {"91": "HIT 91", "vn": "HIT VN"}
SCOPE_LABELS = {"all": "All sites", "ovs": "Overseas plants"}


def stage_label(code):
    if code in STAGES:
        return STAGES[code]
    return tr(STAGE_LABELS[code]) if code in STAGE_LABELS else code


def scope_label(code):
    if code in SCOPE_LABELS:
        return tr(SCOPE_LABELS[code])
    return SITE_SCOPES.get(code, code)


def department_names(codes):
    """'prod,qc' -> 'Production, Quality (QC / QA)'; '*' -> All departments."""
    if codes.strip() == "*":
        return tr("All departments")
    return ", ".join(DEPARTMENTS.get(c.strip(), c.strip())
                     for c in codes.split(",") if c.strip())

# ------------------------------------------------------- display helpers

@app.before_request
def choose_language():
    g.lang = i18n.pick(request.cookies.get(i18n.COOKIE),
                       request.accept_languages)


def current_lang():
    """The visitor's language; English outside a request (scripts, tests)."""
    return getattr(g, "lang", i18n.DEFAULT) if has_app_context() else i18n.DEFAULT


def tr(source, **values):
    """Text in the visitor's language."""
    return i18n.tr(source, current_lang(), **values)


def current_user_name():
    """The name at the top right of every page.

    A MOCKUP for now: [user] mock_name in config.ini, the same for everyone.
    Later this is the one place to take the login name from the main web
    (for example from the request it forwards). '' hides the name.
    """
    return MOCK_USER_NAME


def initials(name):
    """'Chayodom K.' -> 'CK': the round badge beside the name."""
    letters = [w[0] for w in name.replace(".", " ").split() if w[0].isalnum()]
    return "".join(letters[:2]).upper()


def your_systems():
    """The Your Systems page: the systems in [your_systems] slugs, in that
    order, as card rows (each with its latest health check). A slug not in
    data.db is skipped; a system with no link yet is kept, and its card
    says so.

    A DEMO list for now, the same for everyone. Later this is the one place
    to ask AD for the systems of the person who is signed in.
    """
    if not YOUR_SYSTEM_SLUGS:
        return []
    by_slug = {r["link"]["slug"]: r for r in load_dashboard_rows()}
    return [by_slug[s] for s in YOUR_SYSTEM_SLUGS if s in by_slug]


# ---- who "you" are, for Requests related to you ----------------------
# Until AD can say who is signed in, the person picks their department and
# may type their name as it appears on requests. Both are kept in cookies.
REQ_DEPT_COOKIE, REQ_NAME_COOKIE = "req_dept", "req_name"
DEFAULT_REQ_DEPT = "prod"          # the Hub's example profile
MAX_REQ_NAME = 60


def clean_req_dept(code):
    return code if code in DEPARTMENTS else DEFAULT_REQ_DEPT


def clean_req_name(text):
    return " ".join((text or "").split())[:MAX_REQ_NAME]


def request_profile():
    """(department code, name) from the cookies, cleaned."""
    return (clean_req_dept(request.cookies.get(REQ_DEPT_COOKIE, "")),
            clean_req_name(request.cookies.get(REQ_NAME_COOKIE, "")))


def requests_needing_you():
    """How many requests wait on this person - the top bar's badge."""
    return task_tracker.count_flags(
        task_tracker.requests_for(*request_profile()))["need"]


@app.context_processor
def language_helpers():
    lang = current_lang()

    def group_label(name):
        # "Other" and the Hub's areas are the dashboard's own words; any
        # other group name was typed into data.db and stays as it is.
        if name == groups.OTHER_GROUP or name in AREA_GROUPS:
            return tr(name)
        return name

    return {"_": lambda source, **values: i18n.markup(source, lang, **values),
            "lang": lang, "lang_names": i18n.NAMES, "langs": i18n.LANGS,
            "group_label": group_label, "link_types": LINK_TYPES,
            "type_label": lambda code: tr(TYPE_LABELS.get(code, "System (transaction)")),
            "stage_label": stage_label, "scope_label": scope_label,
            "department_names": department_names,
            # a function, so only the page that draws the menu asks
            "requests_needing_you": requests_needing_you,
            "current_user_name": current_user_name, "initials": initials}


@app.route("/lang")
def set_language():
    """The top bar's language picker: remember the choice, go back."""
    back = request.args.get("next", "/")
    # only a path on this site, never somewhere else
    if not back.startswith("/") or back.startswith("//") or "\\" in back:
        back = "/"
    response = redirect(back)
    code = request.args.get("lang", "")
    if code in i18n.LANGS:
        response.set_cookie(i18n.COOKIE, code, max_age=365 * 86400,
                            samesite="Lax")
    return response


# ------------------------------------------------------------------ queries

def load_dashboard_rows():
    """Every link with its latest health check.

    Links come in the order they were added, which is the Hub's order.
    """
    rows = []
    with db.get_conn() as conn:
        links = conn.execute("SELECT * FROM links ORDER BY id").fetchall()
        for link in links:
            lid = link["id"]
            check = conn.execute(
                """SELECT * FROM checks WHERE link_id = ?
                   ORDER BY checked_at DESC LIMIT 1""", (lid,)).fetchone()
            rows.append({"link": link, "check": check})
    return rows


def summary_of(rows):
    active = [r for r in rows if r["link"]["enabled"]]
    checked = [r for r in active if r["check"] is not None]
    return {
        "total": len(active),
        "online": sum(1 for r in checked if r["check"]["ok"]),
        "offline": sum(1 for r in checked if not r["check"]["ok"]),
    }


# --------------------------------------------------------- the counting part

@app.route("/go/<slug>")
def go(slug):
    """The short link users click: count the click, then forward them."""
    with db.get_conn() as conn:
        link = conn.execute("SELECT * FROM links WHERE slug = ?",
                            (slug,)).fetchone()
    if link is None or not link["url"]:
        return render_template("missing.html", slug=slug), 404
    if link["enabled"]:
        ip = (request.headers.get("X-Forwarded-For", "")
              or request.remote_addr or "-").split(",")[0].strip()
        db.record_click(link["id"], date.today().isoformat(), ip)
    # 302: never let browsers cache the redirect, or clicks go uncounted
    return redirect(link["url"], code=302)


# ------------------------------------------------------------------- routes

@app.route("/")
def dashboard():
    """One box per group; ?group=<name> also shows that group's app cards.
    It lives in the URL so the minute reload keeps it open.
    """
    rows = load_dashboard_rows()
    sections = groups.group_rows(rows, GROUP_ORDER)
    used = {r["link"]["stage"] for r in rows}
    return render_template("dashboard.html",
                           rows=rows, summary=summary_of(rows),
                           groups=sections,
                           # the Stage filter offers only stages in use
                           stage_codes=[c for c in STAGE_FILTER_ORDER if c in used],
                           departments=DEPARTMENTS,
                           open_group=groups.find(sections,
                                                  request.args.get("group")),
                           check_interval=CHECK_MIN)


@app.route("/new-system")
def new_system():
    """How a new system gets built, as on the Digital Hub: four steps at
    the factory on test data, then handover to the central team."""
    stages = [(code, name.split(" ", 1)[1]) for code, name in STAGES.items()]
    return render_template("new_system.html", stages=stages)


@app.route("/your-systems")
def your_systems_page():
    """Your Systems: the systems you work in, as cards. A demo list for now
    ([your_systems] in config.ini); later from AD."""
    return render_template("your_systems.html", rows=your_systems())


REQUESTS_SHOWN = 6     # then "Show all", as on the Hub


@app.route("/requests")
def requests_page():
    """Requests related to you: the Task Tracker requests of your
    department, or raised by you, with whose turn it is.

    The form sends ?dept=&name=; they are kept in cookies so the next
    visit (and the top bar's badge) remembers them.
    """
    saved_dept, saved_name = request_profile()
    dept = clean_req_dept(request.args.get("dept", saved_dept))
    name = clean_req_name(request.args.get("name", saved_name))
    tasks = task_tracker.requests_for(dept, name)
    show_all = request.args.get("all") == "1"
    response = app.make_response(render_template(
        "requests.html", dept=dept, name=name, departments=DEPARTMENTS,
        tasks=tasks if show_all else tasks[:REQUESTS_SHOWN],
        total=len(tasks), show_all=show_all, shown_max=REQUESTS_SHOWN,
        counts=task_tracker.count_flags(tasks)))
    if "dept" in request.args or "name" in request.args:
        for key, value in ((REQ_DEPT_COOKIE, dept), (REQ_NAME_COOKIE, name)):
            response.set_cookie(key, value, max_age=365 * 86400, samesite="Lax")
    return response


# --------------------------------------------------------------- background

def start_scheduler():
    scheduler = BackgroundScheduler(daemon=True)
    # first health check a few seconds AFTER the web server is listening
    scheduler.add_job(run_health_checks, "interval", minutes=CHECK_MIN,
                      args=[TIMEOUT_S, SSL_VERIFY], id="health",
                      next_run_time=datetime.now() + timedelta(seconds=5))
    scheduler.start()


def main():
    db.init_db()
    if SAMPLE_MODE:
        import sample_data
        db.seed_samples(PORT)
        sample_data.seed_demo_hits(TREND_DAYS)
    start_scheduler()
    print(f"Dashboard running on http://localhost:{PORT}")
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
