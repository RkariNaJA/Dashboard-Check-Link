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
│ Sidebar: Dashboard,      │        │                                  │
│  Favorites, Requests,    │        │ APScheduler (in-process):        │
│  Your Systems, How to    │        │  health checks every 60 min      │
│  build (stars in browser)│        │                                  │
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

## 5. The sidebar, on every page

Where the sidebar's links lead, where its number comes from, where the Your Systems page gets its list, and how it folds.

```text
┌────────────────────────────────┐        ┌──────────────────────────────────────┐
│ base.html (every page)         │───────▶│ app.py                               │
│ <aside id="side"> on the left  │ calls  │                                      │
│                                │◀───────│ requests_needing_you()               │
│ Apps                           │  data  │  cookies req_dept / req_name ->      │
│  1. Dashboard -> /             │        │  count of flag 'need'                │
│  2. Favorites -> /?fav=1       │        │  -> the red number on item 3         │
│ For you                        │        │                                      │
│  3. Requests related to you    │        │ your_systems(), for the              │
│     -> /requests               │        │ /your-systems page (item 4):         │
│  4. Your Systems               │        │  [your_systems] slugs in             │
│     -> /your-systems           │        │  config.ini -> card rows from        │
│ Guide                          │        │  data.db, in that order              │
│  5. How to build               │        │  (DEMO; later: ask AD instead)       │
│     -> /new-system             │        └──────────────────────────────────────┘
│ then the language picker and   │
│ the signed-in name (mockup)    │
└───────┬────────────────┬───────┘
        │ its button     │ item 2 (on the dashboard)
        ▼                ▼
┌────────────────────┐  ┌────────────────────────────────┐
│ base.html script   │  │ static/dashboard.js            │
│                    │  │                                │
│ desktop: fold to   │  │ #fav-toggle: switch the        │
│ icons and back,    │  │ Favorites view in place        │
│ kept in local-     │  │ (stars in localStorage),       │
│ Storage            │  │ light Favorites, not           │
│ <= 900px: open as  │  │ Dashboard                      │
│ a drawer; closes   │  └────────────────────────────────┘
│ on Esc, the dim    │
│ page or a pick     │
└────────────────────┘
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
