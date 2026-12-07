# Diagram Flow

Diagrams of the Link Watch dashboard, drawn from the code.

## 1. Overview

What runs where and what talks to what.

```text
┌──────────────────────────┐        ┌──────────────────────────────────┐        ┌──────────────────────────┐
│ Team browser             │───────▶│ Link Watch (app.py)              │───────▶│ Internal web apps        │
│ http://SERVER:8090       │  HTTP  │ Flask · python app.py · :8090    │  GET   │ (the links' real URLs)   │
│                          │◀───────│ view-only: changes nothing       │◀───────│                          │
│ Pages:                   │  HTML  │                                  │ status │ 26 of the 60 Hub         │
│  /             dashboard │        │ Routes:                          │        │ systems have a link;     │
│  /new-system   how to    │        │  /go/<slug>   count + 302        │        │ the rest: not listed     │
│                build     │        │  /            dashboard          │        │ yet, never pinged        │
│  /requests     requests  │        │  /new-system  how to build       │        │                          │
│  /your-systems your      │        │  /requests    requests           │        │ (started outside it)     │
│                systems   │        │  /your-systems demo list         │        └──────────────────────────┘
│                          │        │  /lang        language cookie    │
│ Top bar Menu: Requests,  │        │                                  │
│  Your Systems,           │        │ APScheduler (in-process):        │
│  Favorites, How to build │        │  health checks every 60 min      │
│  (favorites in browser)  │        │                                  │
│                          │        │ Settings: config.ini + .env      │
│ Reloads every 60 s       │        └────────────────┬─────────────────┘
└──────────────────────────┘                         │
                               ┌─────────────────────┴─────────────────────┐
                               │ SQLite                                    │ import
                               ▼                                           ▼
               ┌────────────────────────────────┐          ┌────────────────────────────────┐
               │ data.db                        │          │ task_tracker.py                │
               │                                │          │ MOCK DATA, later the           │
               │ links       60 Hub systems:    │          │ Task Tracker                   │
               │             area, type, stage, │          │                                │
               │             departments, site, │          │ 127 requests, snapshot         │
               │             similar tool...    │          │ of 4 Dec 2026                  │
               │             (IT edits)         │          │ requests_for(dept, name)       │
               │ daily_hits  link / day / ip    │          │ count_flags()                  │
               │ checks      kept 30 days       │          └────────────────────────────────┘
               └────────────────────────────────┘
```

## 2. Short link click

How `/go/<slug>` counts a click and forwards the user.

```text
┌──────────────────────────┐        ┌────────────────────────────────────┐        ┌──────────────────────┐
│ User clicks short link   │───────▶│ go(slug) in app.py                 │        │ Real destination     │
│ http://SERVER:8090       │  GET   │                                    │        │ link.url             │
│       /go/task-tracker   │        │ 1. SELECT link WHERE slug = ?      │        │ (the internal app)   │
└──────────────────────────┘        │    not found, or no URL yet?       │        │                      │
                                    │    -> missing.html 404             │        │                      │
                                    │ 2. enabled? -> record_click()      │        │                      │
                                    │    IP = X-Forwarded-For or remote  │        │                      │
                                    │ 3. 302 redirect to link.url        │───────▶│                      │
                                    │    (302 so browsers never cache    │  302   │                      │
                                    │     it and every click counts)     │        │                      │
                                    └─────────────────┬──────────────────┘        └──────────────────────┘
                                                      │ UPSERT hits + 1
                                                      ▼
                                    ┌────────────────────────────────────┐
                                    │ data.db · daily_hits               │
                                    │ one row per link / day / IP        │
                                    │                                    │
                                    │ not shown on the page any more:    │
                                    │ read with SQL (developer guide,    │
                                    │ "Reading the click counts")        │
                                    └────────────────────────────────────┘
```

## 3. Health checks

How the dashboard decides a link is Up or Down.

```text
┌────────────────────────────┐        ┌────────────────────────────────────┐        ┌──────────────────────┐
│ Triggers                   │───────▶│ collector.py                       │───────▶│ Each link's URL      │
│                            │ calls  │ run_health_checks()                │  GET   │                      │
│ APScheduler 'health'       │        │                                    │◀───────│ answers, or times    │
│  every 60 min, first run   │        │ 1. SELECT links WHERE enabled = 1  │ status │ out / refuses        │
│  5 s after startup         │        │    AND url != ''                   │        │                      │
│ (no button: the page is    │        │ 2. check_one_link() each, in turn: │        │                      │
│  view-only)                │        │    GET url, timeout 10 s,          │        └──────────────────────┘
└────────────────────────────┘        │    ssl_verify off, no proxy        │
                                      │    ok = status < 400               │
                                      │ 3. DELETE checks > 30 days         │
                                      └─────────────────┬──────────────────┘
                                                        │ INSERT row
                                                        ▼
                                      ┌────────────────────────────────────┐
                                      │ data.db · checks                   │
                                      │ checked_at, ok, status_code,       │
                                      │ response_ms, error                 │
                                      └─────────────────┬──────────────────┘
                                                        │ newest check per link
                                                        ▼
                                      ┌────────────────────────────────────┐
                                      │ Dashboard (the band and boxes)     │
                                      │                                    │
                                      │ N of M apps online, a red tag      │
                                      │ per down app, the health donut,    │
                                      │ Online / Down, each area box lit   │
                                      │ red while it has a down app,       │
                                      │ a down card's header turns red     │
                                      └────────────────────────────────────┘
```

## 4. Requests related to you

How `/requests` decides whose requests to show, and whose turn each one is. The requests are mock data for now.

```text
┌──────────────────────────┐        ┌──────────────────────────────────────┐
│ Browser                  │───────▶│ requests_page() in app.py            │
│ /requests?dept=mer       │  GET   │                                      │
│          &name=...       │◀───────│ 1. dept, name from the URL, else     │
│                          │  HTML  │    cookies req_dept / req_name,      │
│ Form: Scope of work,     │        │    else Production                   │
│ Your name on requests    │        │ 2. clean: dept must be a known       │
│                          │        │    department, name max 60 chars     │
│ Show all -> ?all=1       │        │ 3. task_tracker.requests_for()       │
└──────────────────────────┘        │ 4. render requests.html: 6 cards,    │
                                    │    or all with ?all=1                │
                                    │ 5. URL had dept or name? ->          │
                                    │    save both in cookies, 1 year      │
                                    └──────────────────┬───────────────────┘
                                                       │ requests_for(dept, name)
                                                       ▼
                                    ┌──────────────────────────────────────┐
                                    │ task_tracker.py (MOCK DATA)          │
                                    │                                      │
                                    │ mine = same department, or the       │
                                    │ requester's name contains name       │
                                    │                                      │
                                    │ flag from the tracker status:        │
                                    │  Test Success -> need  (red)         │
                                    │  Wait Summary -> maybe (amber)       │
                                    │  anything else -> none (grey)        │
                                    │                                      │
                                    │ sorted: need, maybe, none;           │
                                    │ then furthest step, newest           │
                                    └──────────────────────────────────────┘
```

## 5. The Menu, on every page

Where the top bar's Menu leads, where its number comes from, and where the Your Systems page gets its list.

```text
┌────────────────────────────────┐        ┌──────────────────────────────────────┐
│ base.html (every page)         │───────▶│ app.py                               │
│ the top bar's Menu             │ calls  │                                      │
│                                │◀───────│ requests_needing_you()               │
│ <details id="main-menu">       │  data  │  cookies req_dept / req_name ->      │
│  opens without a script;       │        │  count of flag 'need'                │
│  closes on a pick, a click     │        │  -> the red number on item 1         │
│  outside, or Esc               │        │                                      │
│                                │        │ your_systems(), for the              │
│ 1. Requests related to you     │        │ /your-systems page (item 2):         │
│    -> /requests                │        │  [your_systems] slugs in             │
│ 2. Your Systems                │        │  config.ini -> card rows from        │
│    -> /your-systems            │        │  data.db, in that order              │
│ 3. Favorites -> /?fav=1        │        │  (DEMO; later: ask AD instead)       │
│ 4. How to build                │        └──────────────────────────────────────┘
│    -> /new-system              │
└───────────────┬────────────────┘
                │ item 3 (dashboard)
                ▼
┌────────────────────────────────┐
│ static/dashboard.js            │
│                                │
│ #fav-toggle: switch the        │
│ Favorites view in place        │
│ (stars in localStorage),       │
│ light the Menu button          │
└────────────────────────────────┘
```

## 6. Startup

What happens when `python app.py` runs.

```text
┌──────────────────────────┐        ┌────────────────────────────────────┐
│ python app.py            │───────▶│ Module load (app.py)               │
│ (the Windows service     │ import │                                    │
│ pck-dashboard, at boot)  │        │ 1. read .env, fill ${NAME}         │
└──────────────────────────┘        │    in config.ini                   │
                                    │ 2. groups.load_order()  the areas  │
                                    │ 3. [your_systems] slugs,           │
                                    │    [user] mock_name (mockup)       │
                                    │ 4. task_tracker: build the         │
                                    │    mock request list               │
                                    └─────────────────┬──────────────────┘
                                                      │ main()
                                                      ▼
                                    ┌────────────────────────────────────┐
                                    │ main()                             │
                                    │                                    │
                                    │ 1. db.init_db() (create tables,    │
                                    │    add missing columns, e.g. the   │
                                    │    Hub card's)                     │
                                    │ 2. sample_mode? -> seed demo data  │
                                    │ 3. start APScheduler (health)      │
                                    │ 4. app.run(0.0.0.0, 8090)          │
                                    └────────────────────────────────────┘
```
