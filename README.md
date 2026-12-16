# Link Watch

**An internal link dashboard: how often each company link is used, by how many people, and whether it is up right now.**

<p>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask 3" src="https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-single%20file%20db-003B57?logo=sqlite&logoColor=white">
  <img alt="APScheduler" src="https://img.shields.io/badge/APScheduler-health%20checks-6E4C13">
  <img alt="Jinja2 + HTML/CSS/JS, no framework" src="https://img.shields.io/badge/Jinja2-HTML%20%2F%20CSS%20%2F%20JS%2C%20no%20framework-B41717?logo=jinja&logoColor=white">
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
You share:                 http://SERVERNAME:7090/go/hr-form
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

![The dashboard: "3 of 4 apps online." in large type, a glowing health donut, four figure cards, and two group cards - IT lit red with 1 down, Office green - on a dark indigo field with floating status orbs](docs/images/link-watch-dashboard.jpg)

<sub>The dashboard as it opens, shown with the built-in demo links. The big count and the donut say
how many apps are up; the cards beside them give online, down and clicks. Each team's apps sit in a
group card with its own health ring — a group with a down app is lit red even while closed. The
floating orbs are the apps too: green for online, red and pulsing for down.</sub>

---

## What the dashboard shows

**The top of the page answers "is everything up?"** in one line: **24 of 26 apps online.** Beside
it, a health donut splits the apps into online, down and waiting, and four cards give the totals —
online, down, clicks today, clicks all-time. The **Down** card turns red the moment anything stops
answering, and so does the whole background.

**Below it, one card per group** (team), in the order set by `group_order` in `config.ini`. Each
shows how many of its apps are online, a ring and a strip with one segment per app. Click a group to
open its apps; click it again to close it. The page keeps your scroll position when you do.

**Each app gets a tile:**

| On the tile | Meaning |
|---|---|
| **Status** | 🟢 Online / 🔴 Down — rechecked on a timer (`check_interval_minutes`, 30 by default) |
| **Response** | how fast the app answered, in milliseconds |
| **Today** | clicks today / how many different people today |
| **Total** | all-time clicks / all-time different people |
| **Clicks, 14 days** | a bar chart of clicks per day — today's bar is indigo |
| **Start / Restart** | shown when the link has a start command; Start is lit when the app is down |

Down apps come first. **Click a tile** for its detail pop-up — the short link with a Copy button,
uptime, a strip of the last 48 health checks, clicks per day and the recent check results:

![The detail pop-up for a down app: frosted glass panel with its short link and destination, uptime, a strip of red health-check ticks, a 14-day click chart and the recent checks table](docs/images/link-watch-detail.jpg)

The **Jobs** switch at the top turns the same page into the scheduled-jobs view: how many jobs are
passing, a donut, and one card per job with its last run, how long it took, when it is next
expected and its exit code. Click a job for its run history and what it printed. A job can run on
any machine, including someone's own PC: it reports to the dashboard after each run, and the
dashboard never connects to the job's machine.

The page refreshes itself every minute (never while a pop-up is open), and **Check now** forces an
immediate health check.

---

## Features

- **Short links that count clicks** — a `302` redirect on purpose, so browsers keep coming back
  through the dashboard instead of remembering the destination and skipping the count.
- **People, not just hits** — clicks are stored per day *and* per IP, so "12 clicks by 4 people"
  is a question the database can answer.
- **Health checks on a timer** — every destination is called directly (never through the company
  proxy, which would answer instead of the real app and fake the result). A destination can be on
  any machine the dashboard's server can reach, not only the server itself.
- **Start an app again without opening a terminal** — when the server reboots, every internal app
  goes down with it. Each link can be given a start command, which puts a **Start** button next to
  its status, plus **Start all down** to bring everything back in one click. It refuses to start
  something that is already answering, so you can never end up with two copies fighting over the
  same port.
- **Scheduled jobs, not only web apps.** A Windows Scheduled Task runs its job through
  `reporter/report.py`, which sends the exit code and the end of the output to the dashboard.
  The job shows **Failed** when it exits with an error. It shows **Overdue** when no report
  arrives in time, which also catches a task that stopped running or a PC that was off. For a
  program that runs all day and never finishes, `reporter/check_running.py` reports every 30
  minutes whether it is still alive. Only the standard library is used, so the job's machine needs
  no extra packages.
- **Pause without breaking bookmarks** — a paused link stops counting and checking but keeps
  forwarding, so nobody's saved link dies.
- **Tiny, backup-friendly storage** — one SQLite file, `data.db`. Storing one row per day + IP
  instead of one row per click keeps it small forever.
- **Alive, but never in the way** — a dark "control room": glass cards on a glowing indigo field
  that turns warm when something is down. The donut floats and tilts toward the mouse, status orbs
  drift and move aside for the pointer, bubbles rise, and switching Links ↔ Jobs plays a short
  spin-and-burst. The motion is on the dashboard only — Manage links and Edit stay still — and it
  switches off entirely when Windows *Show animations* is off. It is built to stay smooth on a PC
  or RDP session with no graphics card.
- **Reads on any screen** — on a phone or a narrow window the hero stacks, and tables stop being
  tables: each row becomes its own card carrying its column labels, so nothing scrolls sideways.
- **No internet needed** — no CDN, nothing fetched from outside. The fonts (Geist), the animation
  library (GSAP) and the tab icon all ship inside the project, so it works on a server with no
  outside access.

---

![Manage links: add a link, copy its short link, pause or delete it](docs/images/link-watch-manage.jpg)

<sub>**Manage links** — add a destination, get a short link to share, and pause or delete it later.
Shown with the demo links; `servername` stands in for your server's name.</sub>

---

## Running it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:7090**.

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
| **Built with** | Python + [Flask](https://flask.palletsprojects.com/) 3, SQLite (built in), [APScheduler](https://apscheduler.readthedocs.io/) for the timed checks, [requests](https://requests.readthedocs.io/) for the pings, Jinja2 templates, [GSAP](https://gsap.com/) 3.12 for the animations (bundled, no CDN) |
| **The app** | [`app.py`](app.py) — pages, the `/go/<slug>` counting redirect, the scheduler |
| **Health checks** | [`collector.py`](collector.py) — pings every link, saves status + response time |
| **Start / Restart buttons** | [`runner.py`](runner.py) — launches the app behind a link, detached, output to `logs/`; with a `port` it refuses to start over an old copy, and Restart stops that copy first |
| **Scheduled jobs** | [`jobs.py`](jobs.py) reads the `[job:...]` sections and works out Passing / Failed / Overdue. [`reporter/report.py`](reporter/report.py) runs a job and reports it to `POST /jobs/<slug>/report`. [`reporter/check_running.py`](reporter/check_running.py) checks whether a long-running script is still alive |
| **Storage** | [`db.py`](db.py) — `links`, `daily_hits` (per day + IP), `checks` (kept 30 days), `job_runs` (kept 90 days) |
| **Look and feel** | [`static/`](static) — `tokens.css` (colours, glass surfaces, corners), `style.css` (glass header, page hero, cards, forms, buttons), `components.css` (dashboard hero, donut, group cards, tiles, tables), `detail.css` (the pop-up) |
| **Motion** | [`static/motion.css`](static/motion.css) + [`static/motion.js`](static/motion.js) — the lit field, bubbles, status orbs, donut tilt and the Links/Jobs switch, driven by `static/vendor/gsap.min.js` |
| **Settings** | [`config.ini`](config.ini) — port, check interval, timeout, SSL verification, sample mode, start commands, scheduled jobs |
| **Tests** | [`tests/`](tests) — `python -m pytest tests/` (the launcher tests spawn real processes) |

Default port is **7090** (8080 is taken by another app on the dev machine). Changing the port
changes every short link, so pick it before sharing links with people.

---

## Documentation

**[docs/DEVELOPER-GUIDE.md](docs/DEVELOPER-GUIDE.md)** — the full guide: adding and checking
links, changing the port (and checking it is free), opening the firewall, deploying to the server,
starting automatically after a reboot, the scheduled jobs we monitor, every `config.ini` setting,
how the counting and health checks work internally, the database design, and troubleshooting.

---

<sub>Internal tool for HI-TECH APPAREL · `data.db` holds all links and click history and is
excluded by `.gitignore` — back it up by copying that one file.</sub>
