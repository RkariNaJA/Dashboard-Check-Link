# Link Watch — Setup & Developer Guide

> The full guide: how to run it, add and edit systems, the sidebar and its
> pages, change the port, deploy to the server, every setting in
> `config.ini`, how it works inside, and troubleshooting. For a short
> overview of what the project is, see the **[README](../README.md)**.

A small, view-only web dashboard for the IT team. It lists **Hi-Tech
Apparel's systems** the way the Hi-Tech Digital Hub does, shows whether each
one with a link is **online or down**, and hands out **short links** that
count every visit. A **sidebar** on the left holds the **Dashboard**,
**Favorites**, **Requests related to you** (Task Tracker requests, mock data
for now), **Your Systems** and **How to build**, which explains how a new
system gets made. It reads in Thai, English, Vietnamese or Chinese.

Built with Python (Flask) + SQLite. Everything runs and stays on your own
server — no internet needed, nothing leaves your network.

---

## How it works (important to understand)

The dashboard counts clicks using **short links**:

```
You share:                 http://SERVERNAME:8090/go/hr-form
                                        |
                                        v   (dashboard counts the click)
User instantly lands on:   http://SERVERNAME:5000/   (your real app)
```

1. IT adds a link (one row in `data.db`) → it gets a short link like
   `http://SERVERNAME:8090/go/hr-form`
2. You share the **short link** with users (email, Teams, intranet page)
3. Every click is counted (clicks + unique people by IP address), then the
   user is instantly forwarded to the real destination
4. Separately, the dashboard **pings every destination on a timer** (every
   `check_interval_minutes`, 60 by default) to show Online / Down status
   (the response time is recorded too). Systems with no link yet are skipped

> ⚠️ **The dashboard must be running for clicks to be counted.** If it is
> stopped, the short links stop working too. On our server it runs as a
> Windows service, so it starts by itself (see **"Running as a Windows service
> (NSSM)"** below).
>
> ⚠️ Clicks are only counted when people use the **short** link. If someone
> opens the destination address directly, that visit is not counted.

---

## How to run

```
cd "DashBoard Check link"      # the project folder — one level up from this file
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:8090** in your browser.

The first run creates `data.db` (the database) and, if `sample_mode = true`,
4 demo links with fake click history so you can try everything safely.

> **The demo data does not disappear when you turn the flag off.** Both
> seeders (`db.seed_samples` and `sample_data.seed_demo_hits`) only run when
> their table is *empty*, so they never re-seed — but equally, nothing ever
> removes what an earlier run already inserted. Setting
> `sample_mode = false` stops new seeding and nothing else. To actually get
> rid of demo data, delete the demo links (see **"Add, change, pause or delete a link"** below;
> deleting a link cascades to its clicks and check history), or delete
> `data.db` and start over.

---

## How to add and check a link

The dashboard is **view-only**: there is no page for adding, editing or
deleting links, and no button that changes anything. Each system is one row
in the `links` table of `data.db`, and IT changes them there. The dashboard
picks up a change at the next page load; no restart is needed.

### Where the current systems came from

On **2026-12-07** the `links` table was emptied and filled with the **60
systems of the Hi-Tech Digital Hub**: 26 with a link (health-checked, with a
short link) and 34 whose link is not listed yet. The five links there before
(Barcode Label Check, Forming Box, Label Converter Excel, BOM Query Web and
PPS, ACS, WISDOM) were removed, with their clicks and check history.

That was done by a one-off script, `import_hub_systems.py`. It is **not in
this repository**, because it holds the systems' internal addresses; keep a
copy with the server's files. To load the same systems on another copy of
the dashboard, back up `data.db`, then run it with the dashboard folder:

```powershell
py import_hub_systems.py "D:\All Project for PCK\DashBoard Check link"
```

It deletes every row in `links` (their clicks and checks go with them) and
inserts the 60. It does not reset the id counter, so favourites saved in
browsers against old ids never land on a new system.

### The columns of a link

The first group is what every link has; the second group is the Digital
Hub's card, added on 2026-12-07.

| Column | What to put in it |
|---|---|
| `name` | What people see, e.g. `Task Tracker` |
| `slug` | The short-link name: lower-case letters, digits and `-` only, and unique. `task-tracker` gives `http://SERVERNAME:8090/go/task-tracker`. Changing it later breaks links people already saved |
| `url` | The real app, starting with `http://` or `https://`. **Empty (`''`) means no link yet**: the card says *Link not listed yet*, there is no short link (`/go/` answers 404), and it is never health-checked. Set `enabled = 0` for those too |
| `group_name` | The **Area**: one of the ten Hub areas, spelled exactly as in `group_order` in `config.ini` (`Core systems`, `Requests and support`, `Quality`, `Production floor`, `Planning, orders and shipment`, `Materials and warehouse`, `Machines and equipment`, `People and skills`, `Workplace and general affairs`, `Engineering and improvement`). These are translated on screen. Any other name is shown as typed; empty means **Other** |
| `link_type` | `system` (the default, shown as *System (transaction)*), `dashboard` or `report`. Anything else shows as a system |
| `description` | One sentence on what it does. Shown on the card and searchable |
| `owner` | Optional. Whom to call, e.g. `IT · ext. 123`. Searchable only: the card no longer shows it |
| `enabled` | `1` = health-checked and clicks counted (the default); `0` = paused (see below) |
| `departments` | Who uses it: department codes, comma-separated, e.g. `qc,prod`. `*` means **All departments**. Codes: `prod` Production, `qc` Quality (QC / QA), `mer` Merchandise, `pur` Purchase, `pom` POM, `plan` Planning, `smp` Sample Room, `wh` Warehouse, `mnt` Maintenance, `ie` GE / IE / Lean, `hr` HR, `ga` General Affairs, `b2b` B2B, `it` Digital / IT |
| `stage` | `S0` Registered, `S1` POC, `S2` Verified locally, `S3` Handed over, `S4` Central build, `S5` Production (see the **How to build** page), or `LL` (in use at a site, not handed over) or `PL` (planned, not registered) |
| `scope` | Where it is used: `all` (All sites), `91` (HIT 91), `ovs` (Overseas plants) or `vn` (HIT VN) |
| `similar_to` | Optional, e.g. `QA Final Line Report (HIT VN)`. Shown as *Similar tool: …* |
| `host_system` | `Hitech Platform` when the system is a page of the platform: its link then says *Open in Hitech Platform* |
| `proposed` | `1` adds a *Proposed for other plants* tag |
| `description_pending` | `1` adds *Description to be added by the owner.* after the description |

The department names, stage names S0 to S5, system names and descriptions
are master data and stay in English in every language, as on the Hub.

### Add, change, pause or delete a link

The easiest tool is **[DB Browser for SQLite](https://sqlitebrowser.org/)**
(free, nothing to configure): open `data.db`, go to **Browse Data**, pick
the `links` table, edit, then **Write Changes**. Or run SQL from the
dashboard's folder, with the Python that runs the dashboard:

```powershell
cd "<the dashboard folder>"
py -c "import db; c = db.get_conn(); c.execute('INSERT INTO links (name, slug, url, group_name, link_type, description, departments, stage, scope) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', ('HR Request Form', 'hr-form', 'http://SERVERNAME:5000/', 'People and skills', 'system', 'Request leave, overtime and staff documents.', 'hr', 'S5', 'all')); c.commit()"
```

The same pattern does the rest; only the SQL changes:

| To | SQL |
|---|---|
| Change a link | `UPDATE links SET url = 'http://SERVERNAME:5001/', stage = 'S5' WHERE slug = 'hr-form'` |
| **Pause** it: stop counting and checking, but keep forwarding so bookmarks still work | `UPDATE links SET enabled = 0 WHERE slug = 'hr-form'` (`1` resumes it) |
| Give a "not listed yet" system its link | `UPDATE links SET url = 'http://SERVERNAME:5002/', enabled = 1 WHERE slug = 'kaizen-app'` |
| **Delete** it, with all its click and check history | `DELETE FROM links WHERE slug = 'hr-form'` |

> Going through `db.get_conn()` matters for **Delete**: it switches on
> SQLite's foreign keys, which is what removes the link's clicks and checks
> with it. DB Browser has them on by default. A plain `sqlite3` connection
> does not, and would leave orphaned history behind.

A new link counts as **waiting** until the next health check, which runs
every `check_interval_minutes` (60 by default). Then share its short link
with your users.

### Check a link

Open the **Dashboard** page. The top says **HI-Tech Digital Hub**,
then how many apps are online, with a red tag naming each app that is down.
Beside that are the **health donut** and the **Online** and **Down** figures.
Only systems with a link are counted.

Below the search bar is **one box per area**, five to a row on a wide
screen and two on a laptop. Each box has the area's icon in an orange
square, its name, how many apps it has and how many of them are *not
checked* (no link yet, paused, or no result yet), and a status pill at the
bottom: green *● 9 online*, red *● 1 down · 3 online*, or grey *Not checked
yet*. Boxes stay white while all is well; a box with a down app gets a red
edge, border and icon. The icons are set per area name in `area_icons` at
the top of the boxes in `templates/dashboard.html`; any other group name
gets a folder. Click a box to open its cards in a **pop-up**
in the middle of the screen, without reloading the page. Down apps come
first inside an area. `Esc`, the **×** or a click on the dim page around it
closes the pop-up, and the page stays where it was. On a phone the pop-up
fills the screen.

The open area is kept in the address bar (`/?group=Quality`), so the minute
reload opens it again, and a link to `/?group=Quality` opens straight into
that area. Ctrl-click a box to open its area in a new tab. Without
JavaScript the cards show under the boxes instead.

Each card is laid out as on the Digital Hub:

| On the card | Meaning |
|---|---|
| **Name and ☆** | The system, and a star to add it to your favourites (see below) |
| **Red header: ● Down** | Only when the system is down: the header turns red and says *Down* with the HTTP code or the error (e.g. *Down · 503*, *Down · ConnectTimeout*) |
| **Description** | What it does, plus *Description to be added by the owner.* when `description_pending` is set |
| **Department** | Who uses it, or *All departments* |
| **Tags** | Its type, its stage (green S5; amber S1 to S4; blue LL; grey PL and S0), its site, and *Proposed for other plants* |
| **Similar tool** | A system elsewhere that does the same job |
| **Open system ↗** / **Open in Hitech Platform ↗** | Opens it in a new tab, through its short link so the visit is counted. *Link not listed yet* when it has none |

So when an area box is lit red, open it: the down system is the card with
the red header, listed first. A card that is up, not checked yet or paused
looks normal. The same red header shows in search and filter results. The
page refreshes itself every minute.
The health checks run on their own timer; there is no button to force one.

### Reading the click counts

Every click on a short link is still recorded in `daily_hits`, but since
2026-12-07 the page no longer shows clicks. To read them, from the
dashboard's folder:

```powershell
py -c "import db; c = db.get_conn(); [print(*r, sep=' | ') for r in c.execute('SELECT l.name, SUM(h.hits), COUNT(DISTINCT h.ip) FROM links l JOIN daily_hits h ON h.link_id = l.id GROUP BY l.id ORDER BY 2 DESC')]"
```

That prints each system's total clicks and how many different people (IP
addresses) clicked. Add `WHERE h.day = date('now', 'localtime')` before
`GROUP BY` for today only.

### Find an app: search, filters and favorites

- **Search** — type in the search bar, or press `/` anywhere on the
  dashboard. Apps from **every** area are matched as you type, on name,
  description, area, owner, short name, departments, stage, site and similar
  tool. Each word must match, so `defect line` finds an app with both words.
  Press `Esc` to clear.
- **Filters** — four dropdowns beside the search bar: **Type**, **Area**,
  **Stage** and **Department**. **Stage** offers only the stages in use, live
  first. **Department** lists all 14 departments, and a system marked *All
  departments* matches every one, as on the Hub. A filter that is set is
  outlined in orange.
- **Favorites** — tap the **☆** on a card (it turns orange), in an area's
  pop-up or in the results, then pick **Favorites** in the sidebar to see
  only your starred apps. Pick it again to go back to the areas.

Search, filters and Favorites combine: *Report* + *Quality* + `needle` shows
the quality reports that mention needles. While any of them is on, a
**Filtered by …** bar says what, and **Clear filters** resets everything.

They are all kept in the address bar (`?q=...`, `?type=report`,
`?g=Quality` for the Area, `?stage=S5`, `?dept=qc`, `?fav=1`), so the minute
reload keeps them, and a link to `/?fav=1` opens straight into Favorites.
The minute reload also waits while you are typing or a dropdown is open.

Favorites are saved in **the browser**, not on the server: the app has no
login, so this gives everyone their own list. Two things follow from that.
A person's favorites do not follow them to another PC or browser, and
clearing the browser's site data removes them. They are stored under the
`localStorage` key `hta-link-watch-favorites` as a list of link ids, and a
deleted link's star is forgotten the next time the dashboard loads.

### The sidebar: the menu, the language, your name

Every page has a **sidebar on the left**, laid out like the Team Task
Tracker's: the **HT** logo and *HI-Tech Apparel · Link Watch* at the top,
the menu in three sections, then the language picker and the **signed-in
name** at the bottom. It stays in place while the page scrolls.

| Section | Item | What it does |
|---|---|---|
| **Apps** | **Dashboard** | Opens `/`, the HI-Tech Digital Hub |
| | **Favorites** | Shows only your starred apps: on the dashboard it switches the view in place, from any other page it opens the dashboard's Favorites view. The grey number is how many you have starred |
| **For you** | **Requests related to you** | Opens `/requests`. The red number is how many requests wait on you (see "Requests related to you") |
| | **Your Systems** | Opens `/your-systems`: the systems you work in, as cards, with search and a Type filter (see "Your Systems") |
| **Guide** | **How to build** | Opens `/new-system`: how a new system gets built, S0 to S5 (see "How a new system gets built") |

The page you are on is filled light orange in the sidebar. On a desktop its
links work without JavaScript; folding it and the phone drawer need the
script.

**Folding it.** The button left of the logo folds the sidebar to a narrow
strip of icons, as on the Task Tracker, and back. Folded, each icon shows its
name on hover, the red count stays on its icon, the language picker shrinks
to its globe and the name to its initials. Each browser remembers its own
choice (the `localStorage` key `hta-link-watch-side`), so a reload keeps it.

**Phones and tablets** (900px wide and below). The sidebar is hidden and a
slim bar with the menu button and the logo sits at the top of the page. The
button slides the sidebar in from the left over a dimmed page; it closes
again on `Esc`, on a tap on the dimmed page, or once you pick something.

**The signed-in name** comes last, under the language picker: a circle with
the initials, then the name (folded, the circle only; the full name shows on
hover). It is a **MOCKUP for now**: everyone sees the one name set in
`config.ini`:

```ini
[user]
mock_name = Chayodom K.
```

Empty hides it. Restart after changing it (`config.ini` is read at start).
**Later the dashboard will take the login name from the main web.** The
name comes from one function, `current_user_name()` in `app.py`: when the
main web passes the signed-in user along (for example in the request it
forwards), change that function to read it there. The sidebar stays as it
is.

### Language: ไทย, English, Tiếng Việt, 中文
The picker with the globe icon at the bottom of the sidebar switches every
page. The
choice is saved in a `lang` cookie for a year, so each browser remembers
its own. Until someone picks, the browser's own language is used if it is
one of the four, otherwise English.

Labels, buttons, messages, the area names, the types, the stages LL and PL,
and the sites *All sites* and *Overseas plants* are translated. **System
names, descriptions, department names, stage names S0 to S5 and request
titles are not**: they are master data and stay as recorded, as on the Hub.
The dashboard's heading, **HI-Tech Digital Hub**, is a name too: its row in
`i18n.py` holds the same English in every language, so it never changes.

**Adding or changing text on a page.** Every string on screen is written
in English inside `_()` in a template, or `tr()` in `app.py`, and
[`i18n.py`](../i18n.py) holds its Thai, Vietnamese and Chinese in one row:

```python
"Clear filters": ("ล้างตัวกรอง", "Xóa bộ lọc", "清除筛选"),
```

Values go in as `{name}`, in every language: `_("Similar tool: {x}", x=...)`.
`tests/test_i18n.py` reads the templates and `app.py`, and fails if a string
has no row, if a row lost a `{placeholder}`, or if a row is no longer used.
So after changing text, run the tests and add the row they name. Words
taken from the Hub use the Hub's own translations.

## Requests related to you

`/requests` (**Requests related to you** in the sidebar) is the Digital Hub's panel
of Task Tracker requests: the ones of your department, or raised by you,
with whose turn it is.

> ⚠️ **The requests are MOCK DATA for now:** a snapshot of 127 requests
> copied from the Hub on 4 Dec 2026, kept in
> [`task_tracker.py`](../task_tracker.py). The page says so. Later the module
> will read the Task Tracker itself.

**Who "you" are.** Until AD can say who is signed in, the page asks for a
**Scope of work** (your department; Production until you pick) and,
optionally, **Your name on requests**. Both are kept in cookies
(`req_dept`, `req_name`) for a year, so the page and the sidebar's count
remember them. A request is yours if it belongs to that department, or its
requester's name contains what you typed.

**Whose turn it is**, from the tracker status, as on the Hub:

| Tracker status | Flag | Progress |
|---|---|---|
| Test Success | **Your input needed** (red): your turn to test and confirm | Test |
| Wait Summary | **May need your input** (amber): the requirement is not confirmed | Requirement |
| Wait Develop, On Develop, Wait Test, On Testing | **No action for you** (grey): with the Wisdom team | Queued, Develop or Test |

The page lists yours first, then the maybes, then the central team's; six at
first, then **Show all**. Titles, names and tracker statuses stay as
recorded.

**Connecting the real Task Tracker** means changing `task_tracker.py` only.
The rest of the app calls `requests_for(dept, name)` and `count_flags()`,
and reads these fields of each request: `id`, `dept` (a department code as
in the table above), `dept_name`, `title`, `requester`, `status` (the
one-letter code), `status_label`, `step` (0 to 3) and `flag` (`need`,
`maybe` or `none`). When the data is live, also remove the two snapshot
notes ("Task progress is a snapshot…", "Task Tracker snapshot, 4 Dec 2026")
from `templates/requests.html` and their rows from `i18n.py`.

## Your Systems

**Your Systems** in the sidebar opens `/your-systems`, a page of the systems someone
works in, shown as the dashboard's cards: description, departments, tags,
the red **Down** header when one is down (down ones first), the star, and
the Open link through the short link. Above the cards are a **search bar**
and a **Type** filter that work as on the dashboard (`/` to search, *Filtered
by …* and **Clear filters**, kept in the address as `?q=` and `?type=`). For
now it is a **demo list, the same for everyone**, and the page says so. It
is set in `config.ini`:

```ini
[your_systems]
slugs = hitech-platform, task-tracker
```

List short-link names (the `slug` in `data.db`), comma-separated, in the
order to show them, then restart the dashboard (`config.ini` is read at
start). A slug that is not in `data.db` is skipped; a system with no link
yet is shown, and its card says *Link not listed yet*. With none left, the
page says *No systems are listed yet*.

**Later it will come from AD.** The list is built by one function,
`your_systems()` in `app.py`: when AD can say who is signed in, change that
function to ask AD for that person's systems. The page and the sidebar stay
as they are.

## How a new system gets built

**How to build** in the sidebar opens `/new-system`: the Digital Hub's
"How a new system gets built", copied over. It shows the six stages S0 to S5
as a two-lane flow (four steps at the factory on test data, then the central
team on live data), the gate between each step, the two early exits
(*Already exists: use it*, *Planned: join as pilot*) and one card per stage
saying what happens and who holds it.

It is a fixed page: `templates/new_system.html` and `static/new-system.css`.
The stage names come from `STAGES` in `app.py`, the texts from `i18n.py`
(the Hub's own translations). To change a step, edit its English text in the
template and its row in `i18n.py`.

---

## How to check and change the port

The dashboard uses **port 8090** by default (set in `config.ini`):

```ini
[server]
host = 0.0.0.0
port = 8090
```

### Is the port free? (before starting)
Open PowerShell on the machine and run:

```powershell
netstat -ano | findstr :8090
```

- **No output** → the port is free, you are good.
- **Lines with `LISTENING`** → something already uses that port. The last
  number on the line is the process ID; to see which program it is:

  ```powershell
  Get-Process -Id <that number>
  ```

  Then either close that program or pick another port (e.g. `8091`) in
  `config.ini` and restart the dashboard.

> Note: port **8080 is already used by another Python app on the
> development PC** — that is why this project uses 8090.

### After changing the port
- Restart the dashboard: `Restart-Service pck-dashboard` (Administrator
  PowerShell). On a PC where it is not a service: `Ctrl+C`, then
  `python app.py` again
- **All short links change too** (they contain the port!), so only change
  the port before you start sharing links with users
- Tell the team the new address: `http://SERVERNAME:<new port>`

### Can't reach it from another PC?
If `http://SERVERNAME:8090` doesn't open from a colleague's machine, Windows
Firewall on the server is probably blocking it. Allow the port (run as
Administrator on the server):

```powershell
New-NetFirewallRule -DisplayName "Link Watch Dashboard" -Direction Inbound -Protocol TCP -LocalPort 8090 -Action Allow
```

---

## Deploy to the server

1. Copy this whole folder to the server — but **not** `data.db`, so the
   server starts with an empty database instead of your test data
2. In `config.ini` set:
   ```ini
   sample_mode = false
   ```
3. On the server:
   ```
   pip install -r requirements.txt
   python app.py
   ```
   Once it works, stop it and install it as a service so it survives reboots
   (see **"Running as a Windows service (NSSM)"**)
4. Add your real links to `data.db` (see **"How to add and check a link"**),
   or load the Digital Hub's systems with `import_hub_systems.py` (see
   **"Where the current systems came from"**). If any demo links are
   showing, delete them there too — step 2 stops new demo data being created
   but does not remove demo data that already exists (see **How to run**
   above)
5. Point each link at an address **users' browsers can reach** — a server
   name or IP, not `127.0.0.1`. The `/go/` redirect sends the visitor's own
   browser to that address, so `localhost` would send every user to their
   own machine
6. Team opens `http://SERVERNAME:8090`

### Updating a server that is already running

Copying the *whole* folder over an existing install is **not** safe — it
would overwrite two files you care about:

| File | Why not to overwrite it |
|---|---|
| `data.db` | All your links, click history and check history. Copying over it loses everything |
| `config.ini` | The server's copy has `sample_mode = false`, the real port, your group order and your Your Systems list |

So when updating, copy only the code: every `.py` file in the project folder
(`app.py`, `collector.py`, `db.py`, `groups.py`, `i18n.py`,
`task_tracker.py`, `sample_data.py`), plus the whole `templates\` and
`static\` folders.

> Files from older versions that are no longer used can be deleted from the
> server, but are harmless if left: `runner.py`, `jobs.py`, the `reporter\`
> folder, `static\detail.css`, and `manage.html`, `edit.html`,
> `_link_detail.html`, `_group_names.html`, `_keep_group.html`, `_jobs.html`
> and `job_detail.html` in `templates\`. Likewise any `[process:...]`,
> `[jobs]` and `[job:...]` sections in the server's `config.ini` are now
> ignored.

> **Scheduled jobs were removed on 2026-12-07.** The Jobs tab, the job pages
> and the address jobs reported to are gone. A Scheduled Task that still runs
> through `report.py` keeps working: its reports now fail, and `report.py`
> only notes that in its own `report_errors.log`, never failing the job.
> Change such a task (the Excel BOM Compare job was one) back to running its
> command directly. The `job_runs` table stays in an existing `data.db`,
> unused; nothing reads it.

> **New database columns are added by themselves.** When an update adds a
> column (the **Description**, **Owner** and **Type** fields did, and so did
> the Digital Hub card's fields on 2026-12-07), the dashboard adds it to the
> existing `data.db` the next time it starts. Links, clicks and check history
> are kept. Copying a backup of `data.db` first is still a good habit.

> **Paste the new settings into the server's `config.ini`** after this
> update: `group_order` is now the ten Hub areas, one per line, and
> `[your_systems]` and `[user]` are new (see **"Configuration reference"**).

and for `config.ini`, **paste any new settings into the server's existing
file** rather than replacing it. Then restart the dashboard — Python does not
pick up new code while it is running:

```powershell
Restart-Service pck-dashboard      # Administrator PowerShell
```

> `requirements.txt` has not changed since the first release, so there is
> normally no need to run `pip install` again.

> **Copy the whole `static\` folder, not single files.** The styling is
> split across eight stylesheets (`tokens.css`, `style.css`,
> `components.css`, `favorites.css`, `filters.css`, `sidebar.css`,
> `new-system.css`, `requests.css`), the dashboard's script is `dashboard.js`, and the fonts
> live in `static\fonts\`. If a stylesheet is missing, the pages still load but
> lose part of their look. With no `tokens.css` at all, the result is plain
> black text on white. That is the symptom to look for if the dashboard
> suddenly looks unformatted after an update.

> **Restart after every update, and refresh with `Ctrl+F5`.** The running
> dashboard keeps its page templates in memory, so changed templates only
> show after a restart, and browsers may keep the old stylesheets and script
> until a hard refresh.

### Start automatically after a reboot

On our server this is done with **NSSM** — see the next section,
**"Running as a Windows service (NSSM)"**. The Task Scheduler method below
still works and is kept for machines where NSSM is not an option.

**Alternative: Task Scheduler**
1. On the server open **Task Scheduler** → **Create Task…**
2. **General** tab: name it `Link Watch`, tick **Run whether user is logged
   on or not**
3. **Triggers** tab: New → Begin the task: **At startup**
4. **Actions** tab: New →
   - Program/script: `python`
   - Add arguments: `"C:\path\to\DashBoard Check link\app.py"`
   - Start in: `C:\path\to\DashBoard Check link`
5. OK → enter the account password. Done — the dashboard now survives reboots.

**No administrator rights?** Step 2's "Run whether user is logged on or not"
and step 3's "At startup" both need elevation. A trigger of **At log on** for
your own account does not. The dashboard then starts by itself as soon as you
RDP into the server — one step later than "At startup", but it needs no
special permissions.

Either way, this brings back **the dashboard only**. It no longer starts
the apps it watches (see **"What changed for the apps"** below).

---

## Running as a Windows service (NSSM)

*Set up 2026-11-30.* The dashboard runs as the Windows service
**`pck-dashboard`**, managed by [NSSM](https://nssm.cc) (the "Non-Sucking
Service Manager"). Windows starts it at boot and NSSM restarts it if it
crashes — nobody has to open a terminal after a reboot any more.

**Only the dashboard is a service.** Until 2026-12-04 the other apps were
started from the dashboard's **Start** buttons. Those buttons have been
removed, so the dashboard now only watches the apps. Each app needs its own
way back after a reboot (see **"What changed for the apps"**).

### Why this setup (and not Docker)

We looked at putting every project in Docker Compose first, and dropped it:

| Option | Why not |
|---|---|
| Docker Desktop | Not supported on Windows Server 2019 (and needs a paid licence at our size) |
| Linux containers on this server | The server is itself a **VMware VM with nested virtualization turned off**, so neither Hyper-V nor WSL2 can run |
| A separate Linux VM for Docker | Not available to us |
| Windows containers | Possible, but 3–5 GB images, no ready-made Python/Node images, and very little help online |
| Every app as its own NSSM service | Skipped at first, because the dashboard's Start buttons covered the apps. Those were removed on 2026-12-04, so this is now the natural way to bring each app back after a reboot |

A Linux container would also have broken **Windows (Trusted) authentication
to SQL Server**, which most of our apps use. A service running as a domain
account keeps it working with no code changes.

### How it is set up

| Setting | Value | Why |
|---|---|---|
| Service name | `pck-dashboard` (display name *PCK Link Watch Dashboard*) | `pck-` prefix so all our services can be listed with `Get-Service pck-*` |
| NSSM | `C:\Tools\nssm\nssm.exe`, build **2.24-101-g897c7ad** | Installed **once on the server**, not inside any project |
| Program | `C:\Users\Chayodom.k\AppData\Local\Programs\Python\Python314\python.exe app.py` | Full path, because Python is installed for one user only |
| Folder | `D:\All Project for PCK\DashBoard Check link` | |
| Runs as | `HI-GROUP\Chayodom.k` | See "The account" below |
| Startup type | Automatic | Starts at boot |
| `AppKillProcessTree` | **`0`** | See "Why AppKillProcessTree = 0" below |
| Log | `logs\dashboard-service.log` (rotates at 10 MB) | What the dashboard prints — the service has no window |
| Extra environment | `PYTHONUNBUFFERED=1` | Without it Python holds output back and the log lags behind |

All of this is done by **`install-service.ps1`** in the dashboard's folder on the
server. It is **not in this repository**: copy it from the server if you
need to set the service up somewhere else.

```powershell
# PowerShell opened with "Run as administrator"
cd "D:\All Project for PCK\DashBoard Check link"
powershell -ExecutionPolicy Bypass -File .\install-service.ps1             # install
powershell -ExecutionPolicy Bypass -File .\install-service.ps1 -Uninstall  # remove
```

The script asks for the account's Windows password (it is passed to NSSM and
never saved), stops a copy of the dashboard that was started by hand (only
that one process — the apps it started keep running), creates the service,
starts it, and checks that port 8090 answers. If a half-made `pck-dashboard`
is left over from an earlier attempt, it is removed and recreated.

### The account

The service runs as a **domain user**, not the default LocalSystem, for two
reasons:

1. **Python is installed per-user** (in `AppData`). Under LocalSystem, `py`
   cannot find it.
2. **The apps log in to SQL Server with Windows authentication.** Apps started
   from the old Start buttons inherited the dashboard's account, so they
   connected as that user. Any service made for an app later needs a domain
   account for the same reason.

NSSM granted the account the **"Log on as a service"** right automatically
during setup.

> ⚠ **When the account's password changes, update the service**, or it will
> fail to start at the next reboot (Administrator PowerShell):
>
> ```powershell
> C:\Tools\nssm\nssm.exe set pck-dashboard ObjectName "HI-GROUP\Chayodom.k" "<new password>"
> Restart-Service pck-dashboard
> ```
>
> A dedicated service account (one whose password does not expire) would
> remove this chore — ask IT if that becomes a problem.

### Why `AppKillProcessTree = 0`

When NSSM stops a service it normally kills **every process the service
started**, too. The apps launched from the old Start buttons are children of
the dashboard until the server next reboots, so a plain
`Restart-Service pck-dashboard` would take all of them down with it. Setting
`AppKillProcessTree` to `0` makes NSSM stop only the dashboard and leave the
apps running. **Keep it at `0`**: updating the dashboard is a restart.

This setting **does not exist in plain NSSM 2.24** (the 2014 release on the
main download page). It needs build **2.24-101** or later:
`https://nssm.cc/release/nssm-2.24-101-g897c7ad.zip` — copy its
`win64\nssm.exe` to `C:\Tools\nssm\`. `install-service.ps1` checks for this
before it changes anything.

### Checking it is running

No admin rights needed for any of these:

| How | Command / where | Good result |
|---|---|---|
| PowerShell | `Get-Service pck-dashboard` | `Running` |
| PowerShell, more detail | `Get-CimInstance Win32_Service -Filter "Name='pck-dashboard'" \| Select State, StartMode, StartName` | `Running`, `Auto`, `HI-GROUP\Chayodom.k` |
| NSSM | `C:\Tools\nssm\nssm.exe status pck-dashboard` | `SERVICE_RUNNING` |
| Services window | **Win + R** → `services.msc` → *PCK Link Watch Dashboard* | Status *Running*, Startup *Automatic* |
| Browser | `http://<server-ip>:8090` | The dashboard loads |
| Log | `Get-Content "logs\dashboard-service.log" -Tail 20` | Recent `GET ... 200` lines, no tracebacks |

### Day to day

| Task | How (Administrator PowerShell) |
|---|---|
| After editing the code or `config.ini` | `Restart-Service pck-dashboard` |
| Stop / start | `Stop-Service pck-dashboard` / `Start-Service pck-dashboard` |
| See every setting | `C:\Tools\nssm\nssm.exe edit pck-dashboard` (opens a settings window) |

> **Do not run `py app.py` by hand any more** while the service is running —
> the second copy fails with "port in use". To run it in a terminal for
> debugging, `Stop-Service pck-dashboard` first, and start the service again
> when you are done.

### What changed for the apps

> ⚠️ **Since 2026-12-04 the dashboard does not start any app.** The Start,
> Restart and Start all down buttons were removed, and the dashboard became
> view-only.

- Apps already running keep running: they were started by the old buttons
  and `AppKillProcessTree = 0` lets them survive a dashboard restart.
- **After the next server reboot, nothing brings them back.** The dashboard
  returns by itself, but every app stays **Down** until it is started some
  other way: by hand from a terminal, with the command and folder in the
  table under **"This deployment"**, or better, by giving each app its own
  NSSM service or an "At startup" Task Scheduler task.
- If an app crashes, nothing restarts it; it shows as Down.

### Problems hit during the first install (2026-11-30)

| What happened | Cause | Fix (already in the script) |
|---|---|---|
| `Invalid parameter "AppKillProcessTree"` | The plain 2.24 `nssm.exe` was used | Use build 2.24-101; the script now refuses plain 2.24 before touching anything |
| The script crashed on NSSM's message, after already stopping the dashboard | Windows PowerShell 5.1 turns a native program's stderr into an error, and `$ErrorActionPreference = "Stop"` made that fatal. NSSM writes all its messages (in UTF-16) to stderr | NSSM calls now judge success by exit code only |
| Dashboard left down after the failed run | The old copy was stopped before the failure | Started it again by hand; the second run of the fixed script succeeded |

---

## This deployment (Hi-Tech Apparel)

> **Since 2026-12-07 `data.db` holds the Digital Hub's 60 systems** (see
> "Where the current systems came from"), and the apps in the table below
> are no longer listed on the dashboard. They still run on the server, so
> the table stays as the record of how each one is started. To list one
> again, add it as a link.

Everything above is generic. This section records how *our* install is set
up. Links and click history live in `data.db`, which is **excluded by
`.gitignore`** — so a fresh clone starts with no links at all and this table
is the record of what to recreate. The **Started by** column is how each app
is started by hand; the dashboard no longer does it.

**Server:** `<server-ip>` (the `SERVER_IP` value in your local `.env`, kept out of git) · dashboard on port **8090** →
`http://<server-ip>:8090`

| Link (name) | Short link | Port | Started by | Where |
|---|---|---|---|---|
| Forming Box | `/go/forming-box` | 5174 | `npm run dev` | `D:\All Project for PCK\Forming Box File\src` |
| Barcode Label Check | `/go/barcode-label-check` | 5177 | `npm run dev` | `D:\All Project for PCK\Compare PDF Barcode and EXCEL\react-app` |
| Label Converter Excel | `/go/label-converter` | 5178 | `npm run dev` | `D:\All Project for PCK\Make Excel to Excel\src` |
| BOM Query Web | `/go/bom-query-web` | 8000 | `python -m uvicorn main:app --port 8000` | `D:\All Project for PCK\BOM Query Web\src` |
| PPS, ACS, WISDOM | `/go/pps-acs-wisdom-compare` | 8080 (+ backend 5001) | `py .\serve.py` **+** `py -m http.server 8080 --directory dist` | `D:\All Project for PCK\PPS,ACS,WISDOM\DashBoard` (backend) and `D:\All Project for PCK\PPS,ACS,WISDOM\DashBoard\frontend` (frontend) |
| PO-Tracking | `/go/po-tracking` | 9000 | `py -m uvicorn main:app --app-dir src --host 0.0.0.0 --port 9000` | `D:\All Project for PCK\All_PO_Purchasing` |
| PO-RM-Tracking | `/go/po-rm-tracking` | 9010 | `py -m uvicorn app.main:app --host 0.0.0.0 --port 9010` | `D:\All Project for PCK\PO-RM-Tracking-Application_Pporn\backend` |
| Web-Tracking-MyTask | `/go/web-tracking-task` | 9040 | `py -m uvicorn src.app:app --host <server-ip> --port 9040` | `D:\All Project for PCK\Web-Tracking` |
| OMNI-Receive-Web | `/go/omni-receive-web` | 9070 | `py .\src\app.py` | `D:\All Project for PCK\OMNI-Receive-Web` |
| News Forum | `/go/news-forum` | 8770 | — | Runs on the owner's **local PC**, not this server. Its link is `127.0.0.1`, so it only works for the owner and the server's health check always reports it Down |

The dashboard itself runs from `D:\All Project for PCK\DashBoard Check link`
and is deliberately absent from the table — since 2026-11-30 it runs as the
Windows service **`pck-dashboard`** and starts by itself at boot (see
**"Running as a Windows service (NSSM)"**).

### Vite ports: pinned since 2026-11-30

All three Vite apps now have their own port fixed in `vite.config.js`:
**Forming Box 5174, Barcode 5177, Label Converter 5178**, and the dashboard
links match. Before that, Barcode and Label Converter were *both* set to
5175, so whichever started second quietly moved to another port.

`strictPort: true` has **not** been added yet. Until it is, a Vite app whose
port is taken will still drift instead of failing — worth adding to all three.

The history below explains why this mattered.

Originally only **8000** and **8080** were fixed, because those commands name
their port. The three `npm run dev` apps were not: Vite takes 5173 if free and
otherwise walks upward, so **the port each app got depended on the order they
were started in.** Observed on 2026-09-14, within a single afternoon:

```
first look    5174 Forming Box   5175 Label Converter   (5177 closed)
hours later   5174 Forming Box   5175 Barcode!          5176 Label Converter   5177 Barcode
```

Label Converter had moved 5175 → 5176, and Barcode had taken 5175.

**Why this is worse than it sounds.** A drifted port does not always show up
as a red link. If another app has moved into the port your link points at,
the health check gets a perfectly good `200` and the row stays **green** —
while `/go/label-converter` quietly forwards users to the Barcode app. That
happened here and was only caught by comparing each page's `<title>` against
the link that pointed to it:

```
curl -s http://<server-ip>:5176/ | findstr /i "<title>"
```

**The fix is to pin the ports**, in each project's own `vite.config.js`:

```js
export default { server: { port: 5176, strictPort: true } }
```

`strictPort` makes Vite fail loudly rather than drift. Until it is set on all
three, a green row on a Vite link still only means "something answered", not
"the right app answered" — re-check the titles if a row looks suspicious.

---

## Configuration reference (`config.ini`)

| Setting | Meaning | Default |
|---|---|---|
| `[server] host` | `0.0.0.0` = reachable by the whole network | `0.0.0.0` |
| `[server] port` | Port of the dashboard **and** of every short link | `8090` |
| `[health] check_interval_minutes` | How often every link is pinged. One pass is **sequential**, so allow `timeout_seconds` per unreachable link | `60` |
| `[health] timeout_seconds` | How long to wait before calling a link Down | `10` |
| `[health] ssl_verify` | `false` accepts self-signed internal certificates | `false` |
| `[app] sample_mode` | `true` = create demo links/history **when the database is empty**. Set `false` on the server. Turning it off does not delete demo data already in `data.db` | `false` |
| `[dashboard] group_order` | The area boxes, top to bottom. Either comma-separated on one line, or **one per line** (needed when a name has a comma, like *Planning, orders and shipment*; indent every line after the first). Areas not listed come after, alphabetically; links with no area go under **Other** | the ten Hub areas |
| `[your_systems] slugs` | The **Your Systems** page's demo list: short-link names, comma-separated, in the order shown. Later this comes from AD | `hitech-platform, task-tracker` |
| `[user] mock_name` | The **mockup** name at the bottom of the sidebar, the same for everyone; empty hides it. Later the login name comes from the main web | `Chayodom K.` |

`${NAME}` anywhere in `config.ini` is filled from the local `.env` file
(kept out of git) when the dashboard starts.

---

## How it's built — behind the scenes

### The trick: the dashboard doesn't "listen" to your links at all

A common first idea is that the dashboard somehow watches the network or
spies on your apps. It doesn't — that would be complicated and unreliable.
Instead, the dashboard **puts itself in front of the door**:

```
user clicks short link
        |
        v
http://SERVER:8090/go/hr-form      <- this address BELONGS to the dashboard,
        |                             so the click arrives at the dashboard first
        |  1. look up "hr-form" in the database
        |  2. save one row: which link, which day, which IP  (+1 click)
        |  3. answer "302 - go here instead: http://SERVER:5000/"
        v
user's browser jumps to the real app (takes a few milliseconds)
```

So the dashboard never touches your Python/React apps and needs no changes
to them. It simply owns the address people click, counts the visit, and
passes the visitor along. This is exactly how bit.ly and TinyURL work.

The code for this is one small function in `app.py` (route `/go/<slug>`):
find the link → `record_click()` → `redirect(url, code=302)`. The redirect
uses **302 (temporary)** on purpose — a 301 (permanent) would let browsers
remember the destination and skip the dashboard next time, and those clicks
would never be counted.

The status check is separate: a timer wakes up every `check_interval_minutes` (60 by default) and simply
tries to open every destination URL itself (like a robot visitor), timing
how long the answer takes. Online = answered with a normal code, Down = an
error code or no answer within 10 seconds.

### Libraries used (and why)

| Library | Job in this project | Why this one |
|---|---|---|
| **Flask** | The web framework — serves the dashboard pages and the `/go/...` redirect route | Small, simple, perfect for internal tools; one file is enough |
| **APScheduler** | The background timer that runs health checks on the `check_interval_minutes` schedule while the web app keeps serving pages | Runs inside the same process — no separate service or Task Scheduler entry needed for the checks |
| **requests** | Makes the health-check calls to each destination URL and measures response time | The standard way to make HTTP calls in Python. Configured with `trust_env=False` so checks go **directly** to your apps, never through the company proxy (a proxy would answer instead of the real link and fake the result) |
| **sqlite3** *(built into Python)* | The database — one file, `data.db` | Nothing to install or administer; a single file holds everything and is trivial to back up |
| **Jinja2** *(comes with Flask)* | Fills the HTML templates in `templates/` with live numbers | Standard Flask templating |

No JavaScript frameworks, no internet CDNs, no external services. The web
pages are plain HTML + CSS, plus one small script, `static/dashboard.js`,
on every page with cards (the dashboard and Your Systems): search, the
filters, the stars, an area's pop-up, and the minute reload. The Favorites
view and forgetting the stars of deleted links happen on the dashboard only,
since only it lists every app (`templates/base.html` adds a few lines to
fold the sidebar and open it as a drawer on a phone). So everything
works on a server with **no internet access**. That rule covers the styling
too: the Geist fonts are bundled in `static/fonts/` (SIL Open Font License),
and the browser tab icon is written into the page itself rather than loaded
as a file, so a page never waits on something it cannot reach.

### The styling (`static/`)

The look is the **HI-Tech Apparel corporate theme**: white pages, a white
sidebar with an orange-to-red stripe along its top, and orange as the one
accent colour (buttons, links, the page you are on in the sidebar, a filter
that is set). Red on the page
is kept for **down**, and it always comes with a dot and a word, never colour
alone. Green means online.

The stylesheets are loaded in this order by `templates/base.html`; the two
page stylesheets are added by their own page. The order matters: each one
relies on the ones before it.

| File | Holds | Change it when |
|---|---|---|
| `tokens.css` | Every colour, spacing step, corner radius and shadow, plus the bundled fonts | You want to **recolour** the dashboard |
| `style.css` | The page: the band, headings, messages, buttons, footer | You are changing a control or the page frame |
| `components.css` | The data parts: stat tiles, the health donut, the area boxes and their **pop-up**, the **app cards** and their tags | You are changing how a card or the numbers look |
| `favorites.css` | The search bar and the ☆ on each card | You are changing search or favorites |
| `filters.css` | Each link's Type tag, the **four filter dropdowns** and the *Filtered by* bar | You are changing the filters or types |
| `sidebar.css` | The **sidebar**: the logo, the menu and its counts, the language picker, the signed-in name, the folded icon strip and the phone drawer | You are changing the menu |
| `new-system.css` | The **How to build** page: its flow diagram and stage cards | Only that page |
| `requests.css` | The **Requests related to you** page: the form, the counts, the request cards | Only that page |

**To change a colour, edit `tokens.css`.** The other files point at tokens
like `var(--accent)` instead of holding colours of their own, so one edit
there reaches every page. The brand colours are at the top of the file:

| Token | Used for |
|---|---|
| `--brand-orange`, `--brand-red`, `--brand-grad` | The orange-to-red stripe on the sidebar and the phone bar, and the signed-in initials |
| `--accent`, `--action` | Orange fills with white text on them: main buttons, the active Favorites count |
| `--accent-mark` | Orange text and lines on white: links, hover states, the card's Open link |
| `--ok`, `--bad`, `--wait` | Online green, down red, not-checked-yet grey |
| `--warn`, `--info`, `--idle`, `--panel-2` | The Hub's amber (stages S1 to S4, *Similar tool*, *May need your input*), blue (stage LL), grey tags, and the card background |

There is one theme only. The dashboard no longer switches to dark with
Windows.

The **one exception** is the logo. `templates/base.html` holds its colours
directly, because an icon has to be readable before any stylesheet has
loaded:

| In `base.html` | What it colours |
|---|---|
| the `brand_mark()` macro (white **HT** on the orange-to-red gradient; used twice, with the gradient ids `brand-g` and `brand-g-bar`) | the logo in the sidebar and in the phone's top bar |
| the `%23...` codes inside the `rel="icon"` line | the browser-tab icon: white **HT** on the orange-to-red gradient (a `#` is written `%23` inside that line) |
| `<meta name="theme-color">` | the browser's own bar colour on mobile |

The **HT** monogram is a stand-in, not the official company logo. To use the
real logo, change the `brand_mark()` macro in `base.html` to an `<img>` of
the logo file placed in `static/`, about 32 px high.

### How one health-check pass runs

`collector.run_health_checks()` walks the enabled links that have a URL
**one at a time** in a single loop — there is no concurrency. A link that answers costs a few
milliseconds, but a link that is unreachable costs the full
`timeout_seconds` before `requests` gives up.

So the worst case for a whole pass is roughly:

```
timeout_seconds  x  number of unreachable links
```

With `timeout_seconds = 10` and 4 dead links, one pass takes ~40 seconds.
(Only links whose packets are *dropped* cost the full timeout. A port that
actively refuses the connection fails in milliseconds, so real passes are
often much faster than the worst case.)
That has a consequence worth knowing when testing: **for up to a minute after
a restart, the dashboard is still showing the previous pass's results.** Rows
update as the loop reaches them, not all at once. If you change a link's URL
and restart, wait for a full pass before judging the result — otherwise you
are reading stale rows and will blame the wrong thing.

To force a complete pass immediately instead of waiting, run it
synchronously on the server:

```
python -c "import collector; collector.run_health_checks(10, False)"
```

Each ping uses a `requests` session with `trust_env = False` so the corporate
proxy is bypassed — a proxy would answer on the app's behalf and report a
healthy link that is actually down.

---

### The database (3 tables in `data.db`)

| Table | One row means | Used for |
|---|---|---|
| `links` | one system: name, short name, destination, enabled, area, type, description, owner, and the Hub card's departments, stage, site, similar tool, platform, proposed and description-pending | the area boxes and cards; IT edits it directly (see "How to add and check a link") |
| `daily_hits` | "link X was clicked N times by IP Y on day Z" | click and **people** counts (unique IPs); no longer shown on the page, read them with SQL (see "Reading the click counts") |
| `checks` | one health check result (ok?, HTTP code, milliseconds) | Online/Down in the band and the area boxes (kept 30 days) |

A `data.db` from before 2026-12-07 also has a `job_runs` table from the
removed Jobs view. Nothing reads it; it can be dropped or left.

`db.init_db()` runs on every start. It creates missing tables, and adds any
`links` column an older `data.db` is missing (`group_name`, `description`,
`owner`, `link_type`, and the Hub card's columns), so updating never needs a
manual database step.

Favorites are **not** in the database: they live in each browser (see
"Find an app: search, filters and favorites"). Neither are the requests:
they are mock data in `task_tracker.py`, and your department and name for
them are cookies.

Storing clicks per **day + IP** (instead of one row per click) keeps the
database tiny forever, while still answering every question about use:
total clicks (sum), unique people (count different IPs), and use per day
(group by day).

---

## Files

| File | What it is |
|---|---|
| `app.py` | The web app: pages, short-link redirect (`/go/...`), scheduler, language picker, the Hub card's master lists (areas, departments, stages, sites), Your Systems, who "you" are for requests, the signed-in name (`current_user_name()`, a mockup) |
| `collector.py` | Health checks (ping every link that has a URL, save status + speed) |
| `groups.py` | Sorts the links into area boxes in `group_order` |
| `task_tracker.py` | **Mock data**: the Task Tracker snapshot behind **Requests related to you**, and how a request is matched and flagged. Later it will read the Task Tracker |
| `db.py` | Database (SQLite) — tables and click recording |
| `i18n.py` | The Thai, Vietnamese and Chinese for every English string on screen, and how the language is picked |
| `sample_data.py` | Demo data for local testing only |
| `config.ini` | All settings (port, intervals, sample mode, area order, Your Systems, the mockup user name) |
| `data.db` | The database file — **this is your data; back it up** |
| `logs/` | `dashboard-service.log`, the dashboard's own output when it runs as a service, plus the logs of apps the old Start buttons launched. Not backed up |
| `install-service.ps1` | *On the server only, not in this repository.* Installs (or with `-Uninstall`, removes) the `pck-dashboard` Windows service with NSSM. Run as Administrator |
| `import_hub_systems.py` | *Not in this repository* (it holds internal addresses). Replaced the links with the Digital Hub's 60 systems on 2026-12-07 |
| `tests/` | `python -m pytest tests/` — the health-check tests start a real local web server |
| `templates/` | The web pages (Jinja2): `base.html` frame (the sidebar: menu, language picker, signed-in name; the phone's top bar), `dashboard.html` (the band, search and filters, area boxes and their pop-up, cards; its script is `static/dashboard.js`), `new_system.html` (How to build), `requests.html` (Requests related to you), `your_systems.html` (Your Systems), `_card.html` (the app card) and `_finder.html` (the search bar and filters), both shared by the dashboard and Your Systems, `_page_script.html` (the page script and its words), `_type_tag.html` (a link's Type tag), `missing.html` |
| `static/` | The styling: `tokens.css` (theme colours), `style.css` (page, buttons), `components.css` (donut, area boxes and their pop-up, cards), `favorites.css` (search, stars), `filters.css` (type tags, filters), `sidebar.css` (the sidebar), `new-system.css`, `requests.css`, `dashboard.js` (search, filters, the stars, the area pop-up, minute reload; on the dashboard and Your Systems), and `fonts/` |
| `README.md` | GitHub landing page — what the dashboard is, for anyone |
| `docs/DEVELOPER-GUIDE.md` | this file — setup, deployment, settings, internals |
| `docs/Diagram Flow.md` | box-and-arrow diagrams of what talks to what |
| `docs/images/` | the README's screenshots |

**Backup** = copy `data.db` somewhere safe (links, click history, and check
history are all inside this one file).

## Troubleshooting

| Problem | Fix |
|---|---|
| Page doesn't open | Is the service running? `Get-Service pck-dashboard`. If it is Stopped, start it (`Start-Service pck-dashboard`, as Administrator) and read `logs\dashboard-service.log` |
| Service won't start / stops right away | Usually the account password changed — update it (see "The account" under **Running as a Windows service**). Otherwise the reason is at the bottom of `logs\dashboard-service.log` |
| Service says Running but the page doesn't open | Read `logs\dashboard-service.log` for a Python error, and check nothing else holds port 8090 (`netstat -ano \| findstr :8090`) |
| "Port already in use" when running `py app.py` by hand | The service is already running the dashboard. Use the service, or `Stop-Service pck-dashboard` first to debug in a terminal |
| Restarting the service killed all the apps | `AppKillProcessTree` is not `0`. Check with `C:\Tools\nssm\nssm.exe get pck-dashboard AppKillProcessTree`; set it with `... set pck-dashboard AppKillProcessTree 0`. Needs NSSM 2.24-101 or later |
| "Port already in use" error at start | See "How to check and change the port" above |
| Link shows Down but works in browser | The server pings the **destination URL** directly — make sure that URL is reachable *from the server itself*, not only from your PC |
| Clicks not increasing | Users are probably opening the destination directly instead of the short `/go/` link |
| Works on server, not from other PCs | Open the firewall port (command above) |
| **Every app is Down after a server reboot** | Expected: the dashboard no longer starts the apps. Start each one with its command from **"This deployment"**, and give each its own service or startup task so it comes back by itself (see **"What changed for the apps"**) |
| **A new link stays on Waiting** | It is checked at the next health-check pass, up to `check_interval_minutes` later. To check now, run the pass by hand (see "How one health-check pass runs") |
| **Demo links still showing after `sample_mode = false`** | The flag only stops *new* seeding; it never deletes. Delete the demo links (see "How to add and check a link") — deleting a link also removes its clicks and check history — or delete `data.db` to start clean |
| **A link is Down but the app is definitely running** | Check the **port** first: `python -c "import socket;s=socket.socket();s.settimeout(2);print(s.connect_ex(('SERVER-IP',PORT))==0)"`. `True` means something is listening and the URL is wrong; `False` means nothing is there. For Vite apps the port is the usual culprit |
| **Status looks wrong right after a restart** | Checks run sequentially and a dead link costs `timeout_seconds` each, so a full pass can take ~40s. Until it finishes you are seeing the *previous* pass. Wait a full pass, or run one by hand, before concluding anything |
| **My favorites disappeared** | Favorites are kept in the browser, not on the server. They do not carry over to another PC or browser, and clearing the browser's site data or using a private window loses them. Star the apps again |
| **Search finds nothing** | Every word typed must match the app's name, description, area, owner, short name, departments, stage, site or similar tool, and every filter that is set must match too. Try fewer words, or **Clear filters**, and check in `data.db` that the link has not been deleted |
| **New card fields, pages or the sidebar missing after an update** | The dashboard is still running the old code or templates. Restart it (`Restart-Service pck-dashboard`), then refresh the browser with `Ctrl+F5`. The database columns are added on start; existing links get empty card fields until they are filled in |
| **The sidebar shows only icons** | It was folded. Click the button at its top to unfold it; each browser remembers its own choice. On a phone the sidebar is hidden: the button at the top left of the page opens it |
| **A card says "Link not listed yet"** | Its `url` is empty. Give it its link (see "Add, change, pause or delete a link") and set `enabled = 1` so it is health-checked |
| **Requests shows the wrong department or nobody's requests** | Pick your **Scope of work** (and optionally your name) at the top of the page; it is remembered in cookies, so a new browser starts at Production again. The requests are a fixed snapshot until the Task Tracker is connected |
| **Your Systems says "No systems are listed yet"** | None of the slugs in `[your_systems]` is in `data.db`. Check the spelling against the `slug` column, then restart (`config.ini` is read at start) |
| **A page is still in English after picking another language** | Text that is not translated yet falls back to English instead of breaking. `python -m pytest tests/test_i18n.py` names every string with no translation |
| **Thai or Chinese shows as boxes** | The bundled Geist font has no Thai or Chinese; Windows supplies them (Leelawadee UI, Microsoft YaHei). On a PC without those fonts, install the Thai or Chinese language pack |
| **A Vite app starts but the link is still Down** | If its usual port was taken, Vite quietly moves to the next one, so the saved link no longer matches. The terminal shows the port it actually chose — update the link, then pin the port with `strictPort` (see "Vite ports" under **This deployment**) so it cannot drift again |
