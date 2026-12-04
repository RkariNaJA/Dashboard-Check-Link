# Link Watch

**An internal link dashboard: how often each company link is used, by how many people, and whether it is up right now.**

<p>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask 3" src="https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-single%20file%20db-003B57?logo=sqlite&logoColor=white">
  <img alt="APScheduler" src="https://img.shields.io/badge/APScheduler-health%20checks-6E4C13">
  <img alt="Jinja2 + plain HTML/CSS" src="https://img.shields.io/badge/Jinja2-plain%20HTML%20%2F%20CSS-B41717?logo=jinja&logoColor=white">
  <img alt="No internet required" src="https://img.shields.io/badge/runs-fully%20on--premises-0A7EA4">
  <img alt="Status: internal deployment" src="https://img.shields.io/badge/status-internal%20deployment-success">
</p>

Built for the IT team at **Hi-Tech Apparel**. It hands out short links for the internal apps,
counts every click, and pings each destination every few minutes so a broken tool is noticed before
someone reports it. Runs on your own server — no internet, no external service, nothing leaves the
network.

---

## The problem it solves

Internal apps get shared as raw addresses like `http://SERVERNAME:5000/`, and after that nobody
knows anything: is this tool actually used? by how many people? has it been down since Tuesday?

Link Watch answers all three by **putting itself in front of the door** — the same trick bit.ly
uses:

```
You share:                 http://SERVERNAME:8090/go/hr-form
                                        |
                                        v   (the click is counted here)
User instantly lands on:   http://SERVERNAME:5000/   (your real app)
```

1. Add a link in the dashboard → you get a short link like `.../go/hr-form`
2. Share the **short** link (email, Teams, intranet page)
3. Every click is recorded — total clicks and how many different people (by IP) — then the visitor
   is forwarded on in a few milliseconds
4. Separately, every destination is pinged on a timer, giving Online / Down and a response time

Your apps need **no changes at all** — the dashboard never touches them, it just owns the address
people click.

![The dashboard in the HI-Tech Apparel theme: 3 of 4 apps online with the down one named, a health donut, the search bar, the group boxes, and one tile per app with its description, a favorite star, clicks and response time](docs/images/link-watch-dashboard.jpg)

<sub>The dashboard with the demo data (`sample_mode`), addresses blurred. The orange-to-red brand bar holds the
**★ Favorites** button. Under the **HI-Tech Apparel System Status** title, one line says how many
apps are up, and every app that is down gets a red tag. Below that are the search bar, one box per
group, and, for the open group, a tile per app. Each tile shows what the app is for, and a down app
also shows whom to contact. Down apps come first.</sub>

---

## What the dashboard shows

The page starts with the **HI-Tech Apparel System Status** title and a status line underneath, for
example *● 3 of 4 apps online*. Every app that is down gets its own red tag next to it. Beside them
are a **health donut** and the running totals: online, down, clicks today, clicks all-time.

Under that is a **search bar**, then **one box per group** (team). A group with a down app is lit
red even while it is closed. Click a group to open its apps as tiles:

| On each tile | Meaning |
|---|---|
| **Status** | 🟢 Online / 🔴 Down: rechecked on a timer (`check_interval_minutes`, 30 by default) |
| **☆ star** | tap to make it a favorite. It fills orange, and the app is kept in **★ Favorites** |
| **Name and description** | what the app is called, and in a sentence what it is for |
| **Contact** | shown only while the app is down: its owner, so people know whom to call |
| **Response** | how fast the link answered, in milliseconds |
| **Today / Total** | clicks / how many different people, today and all-time |
| **14-day chart** | clicks per day, with today's bar in orange |
| **Start / Restart** | for apps with a start command in `config.ini` |

Click a tile for its **detail pop-up**. It shows the full description, the owner, the short link
with a Copy button, uptime, a strip of the last 48 health checks, and a bigger click chart.

The page refreshes itself every minute and keeps your search and Favorites view. It never reloads
while a pop-up is open or while you are typing a search. **Check now** forces an immediate health
check.

---

## Features

- **Short links that count clicks** — a `302` redirect on purpose, so browsers keep coming back
  through the dashboard instead of remembering the destination and skipping the count.
- **People, not just hits** — clicks are stored per day *and* per IP, so "12 clicks by 4 people"
  is a question the database can answer.
- **Health checks on a timer** — every destination is called directly (never through the company
  proxy, which would answer instead of the real app and fake the result).
- **Start an app again without opening a terminal** — when the server reboots, every internal app
  goes down with it. Each link can be given a start command, which puts a **Start** button next to
  its status, plus **Start all down** to bring everything back in one click. It refuses to start
  something that is already answering, so you can never end up with two copies fighting over the
  same port.
- **Search** — type in the search bar, or press `/` from anywhere on the page, to find an app
  across every group. It matches the name, the description, the group, the owner and the `/go/`
  short name. `Esc` clears it.
- **Favorites** — tap the ☆ on any app, then use **★ Favorites** at the top right to see only those
  apps. The list is kept in each person's own browser, so there is no login and everyone has their
  own. It does not follow someone to another PC or browser.
- **A description and an owner for every link** — both optional, set on **Manage links**. The
  description tells users what an app is for, and the owner tells them whom to call when it is
  down.
- **Pause without breaking bookmarks** — a paused link stops counting and checking but keeps
  forwarding, so nobody's saved link dies.
- **Tiny, backup-friendly storage** — one SQLite file, `data.db`. Storing one row per day + IP
  instead of one row per click keeps it small forever.
- **Reads on any screen** — on a phone or a narrow window the table stops being a table: each link
  becomes its own card carrying its column labels, so nothing has to be scrolled sideways.
- **HI-Tech Apparel corporate theme** — white pages, an orange-to-red brand bar and orange
  accents. Every colour is a token in one file (`static/tokens.css`). Red on the page always means
  "down" and always comes with a dot and a word, so status is never shown by colour alone.
- **No internet needed** — plain HTML + CSS pages with a few small inline scripts. No JS framework,
  no CDN. The fonts are bundled in `static/fonts`, and the tab icon is inlined, so nothing is ever
  fetched from outside. Works on a server with no outside access.

---

![Manage links: add a link with its group, description and owner, copy its short link, edit, pause or delete it](docs/images/link-watch-manage.jpg)

<sub>**Manage links** (demo data, addresses blurred): add a destination with an optional group, description and owner,
get a short link to share, and edit, pause or delete it later. Each link's description and owner
show under its name.</sub>

---

## Running it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:8090**.

The first run creates `data.db`, and with `sample_mode = true` in `config.ini` it also creates 4
demo links with fake click history so you can try everything safely. Set `sample_mode = false` on
the real server.

> **Setting `sample_mode = false` does not remove demo data that is already there.** The seeder
> only skips when the database is empty, so demo links created by an earlier run stay in `data.db`
> and keep showing on the dashboard. Delete them on the **Manage links** page (or start fresh by
> deleting `data.db`) — the flag alone only stops *new* seeding.

> The dashboard has to stay running for clicks to be counted — the short links are served by it.
> On a server, start it automatically (Task Scheduler recipe in the guide).
>
> The dashboard cannot start *itself* — it is the one thing you launch by hand (or by scheduled
> task) after a reboot. Once it is up, its Start buttons bring back everything else.
>
> **Start** never replaces a copy that is already running. To load a new version (new files
> copied to the server), press **Restart**: it stops whatever holds the app's `port` (set in
> `config.ini`) and starts it fresh. Without a `port`, Start can launch a second copy that dies
> on "address already in use" while the **old** version keeps serving.
>
> Clicks are only counted through the **short** link. Opening the destination address directly is
> invisible to the dashboard.

---

## Under the hood

| | |
|---|---|
| **Built with** | Python + [Flask](https://flask.palletsprojects.com/) 3, SQLite (built in), [APScheduler](https://apscheduler.readthedocs.io/) for the timed checks, [requests](https://requests.readthedocs.io/) for the pings, Jinja2 templates |
| **The app** | [`app.py`](app.py) — pages, the `/go/<slug>` counting redirect, the scheduler |
| **Health checks** | [`collector.py`](collector.py) — pings every link, saves status + response time |
| **Start / Restart buttons** | [`runner.py`](runner.py) — launches the app behind a link, detached, output to `logs/`; with a `port` it refuses to start over an old copy, and Restart stops that copy first |
| **Storage** | [`db.py`](db.py) — `links` (name, short name, destination, group, description, owner), `daily_hits` (per day + IP), `checks` (kept 30 days), `job_runs`. New columns are added to an existing `data.db` automatically on start |
| **Look and feel** | [`static/`](static) — `tokens.css` (every colour of the HI-Tech Apparel theme), `style.css` (brand bar, page shell, forms, buttons), `components.css` (stat tiles, health dial, tables, app tiles, charts), `favorites.css` (search bar, stars, Favorites button, descriptions), `detail.css` (the app pop-up) |
| **Search and favorites** | the script at the bottom of [`templates/dashboard.html`](templates/dashboard.html) filters the tiles in the browser; favorites are saved in the browser's `localStorage`, not on the server |
| **Settings** | [`config.ini`](config.ini) — port, check interval, timeout, SSL verification, sample mode, start commands |
| **Tests** | [`tests/`](tests) — `python -m pytest tests/` (the launcher tests spawn real processes) |

Default port is **8090** (8080 is taken by another app on the dev machine). Changing the port
changes every short link, so pick it before sharing links with people.

---

## Documentation

**[docs/DEVELOPER-GUIDE.md](docs/DEVELOPER-GUIDE.md)** — the full guide: adding and checking
links, search and favorites, changing the port (and checking it is free), opening the firewall, deploying to the server,
starting automatically after a reboot, every `config.ini` setting, how the counting and health
checks work internally, the database design, and troubleshooting.

---

<sub>Internal tool for HI-TECH APPAREL · `data.db` holds all links and click history and is
excluded by `.gitignore` — back it up by copying that one file.</sub>
