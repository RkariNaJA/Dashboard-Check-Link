# Diagram Flow

Diagrams of the Link Watch dashboard, drawn from the code.

## 1. Overview

What runs where and what talks to what.

```text
┌──────────────────────────┐        ┌────────────────────────────────┐        ┌──────────────────────────┐
│ Team browser             │───────▶│ Link Watch (app.py)            │───────▶│ Internal web apps        │
│ http://SERVER:8090       │  HTTP  │ Flask · python app.py · :8090  │  GET   │ (the links' real URLs)   │
│                          │◀───────│                                │◀───────│                          │
│ Pages:                   │  HTML  │ Routes:                        │ status │ barcode, forming-box,    │
│  /         dashboard     │        │  /go/<slug>    count + 302     │        │ bom-query-web :8000,     │
│  /manage   add/edit      │        │  /             dashboard       │        │ pps :5001/:8080,         │
│  /jobs/<slug>            │        │  /manage       links CRUD      │        │ omni-receive :9070,      │
│ Favorites: in browser    │        │  /links/<id>/start|restart     │───────▶│ po-tracking :9000, ...   │
│ Reloads every 60 s       │        │  /services/start-all           │ start  │                          │
└──────────────────────────┘        │  /refresh      check now       │        └──────────────────────────┘
                                    │  /jobs/<slug>/report (POST)    │
┌──────────────────────────┐        │                                │
│ Job server (any host)    │───────▶│ APScheduler (in-process):      │
│ Windows Scheduled Task   │  POST  │  health checks every 30 min    │
│                          │        │  purge job_runs every 24 h     │
│ report.py <slug>         │  JSON  │                                │
│ --url http://SERVER:8090 │        │ Settings: config.ini + .env    │
│ -- <the job command>     │        └───────────────┬────────────────┘
└──────────────────────────┘                        │ SQLite
                                                    ▼
                                    ┌────────────────────────────────┐
                                    │ data.db                        │
                                    │                                │
                                    │ links       slug -> url, group │
                                    │             description, owner │
                                    │ daily_hits  link/day/ip        │
                                    │ checks      kept 30 days       │
                                    │ job_runs    kept 90 days       │
                                    └────────────────────────────────┘
```

## 2. Short link click

How `/go/<slug>` counts a click and forwards the user.

```text
┌──────────────────────────┐        ┌────────────────────────────────────┐        ┌──────────────────────┐
│ User clicks short link   │───────▶│ go(slug) in app.py                 │        │ Real destination     │
│ http://SERVER:8090       │  GET   │                                    │        │ link.url             │
│       /go/hr-form        │        │ 1. SELECT link WHERE slug = ?      │        │ (the internal app)   │
└──────────────────────────┘        │    not found? -> missing.html 404  │        │                      │
                                    │ 2. enabled? -> record_click()      │        │                      │
                                    │    IP = X-Forwarded-For or remote  │        │                      │
                                    │ 3. 302 redirect to link.url        │───────▶│                      │
                                    │    (302 so browsers never cache    │  302   │                      │
                                    │     it and every click counts)     │        └──────────────────────┘
                                    └─────────────────┬──────────────────┘
                                                      │ UPSERT hits + 1
                                                      ▼
                                    ┌────────────────────────────────────┐
                                    │ data.db · daily_hits               │
                                    │ one row per link / day / IP        │
                                    │ -> clicks today, visitors, 14-day  │
                                    │    trend on the dashboard          │
                                    └────────────────────────────────────┘
```

## 3. Health checks

How the dashboard decides a link is Up or Down.

```text
┌────────────────────────────┐        ┌────────────────────────────────────┐        ┌──────────────────────┐
│ Triggers                   │───────▶│ collector.py                       │───────▶│ Each link's URL      │
│                            │ calls  │ run_health_checks()                │  GET   │                      │
│ APScheduler 'health'       │        │                                    │◀───────│ answers, or times    │
│  every 30 min, first run   │        │ 1. SELECT enabled links            │ status │ out / refuses        │
│  5 s after startup         │        │ 2. check_one_link() each:          │        └──────────────────────┘
│ POST /refresh (button)     │        │    GET url, timeout 10 s,          │
│ Add link -> check that one │        │    ssl_verify off, no proxy        │
└────────────────────────────┘        │    ok = status < 400               │
                                      │ 3. DELETE checks > 30 days         │
                                      └─────────────────┬──────────────────┘
                                                        │ INSERT row
                                                        ▼
                                      ┌────────────────────────────────────┐
                                      │ data.db · checks                   │
                                      │ checked_at, ok, status_code,       │
                                      │ response_ms, error                 │
                                      └─────────────────┬──────────────────┘
                                                        │ last 48 checks per link
                                                        ▼
                                      ┌────────────────────────────────────┐
                                      │ Dashboard                          │
                                      │ Up / Down dot, uptime %,           │
                                      │ status strip in detail pop-up      │
                                      └────────────────────────────────────┘
```

## 4. Start / Restart buttons

How the dashboard launches the apps listed in `[process:*]` sections.

```text
┌────────────────────────┐        ┌────────────────────────────────────┐        ┌────────────────────────────┐
│ Dashboard buttons      │───────▶│ app.py                             │        │ runner.launch(proc)        │
│                        │  POST  │                                    │        │                            │
│ Start    (one link)    │        │ Start / Start all:                 │        │ 1. cwd exists? no -> error │
│ Restart  (one link)    │        │ 1. no [process:*] for it? -> error │        │ 2. port set and taken?     │
│ Start all (every link  │        │ 2. live check: online? -> skip     │        │    -> error, use Restart   │
│   that is down)        │        │ 3. runner.start_link()             │───────▶│ 3. cmd.exe /c <command>    │
└────────────────────────┘        │ Restart:                           │  each  │    detached, no stdin      │
                                  │ 1. runner.restart_link()           │        │ 4. output appended to      │
                                  │    stop_port(port) via netstat     │        │    logs/<name>.log         │
                                  │    + taskkill /T /F, then launch   │        └─────────────┬──────────────┘
                                  │                                    │                      │ spawns
                                  │ 4. wait 4 s, re-check each link    │                      ▼
                                  │ 5. flash result, back to group     │        ┌────────────────────────────┐
                                  └────────────────────────────────────┘        │ The app process            │
                                                                                │ e.g. npm run dev,          │
                                                                                │ py -m uvicorn ... --port   │
                                                                                └────────────────────────────┘
```

## 5. Scheduled job reports

How a batch job on another server reports its run, and how its status is worked out.

```text
┌──────────────────────────┐        ┌────────────────────────────────┐        ┌────────────────────────────┐
│ Windows Scheduled Task   │───────▶│ reporter/report.py             │───────▶│ app.py report_job_run()    │
│ on the job's own server  │  runs  │ standard library only          │  JSON  │ POST /jobs/<slug>/report   │
│                          │        │                                │◀───────│                            │
│ runs report.py instead   │        │ 1. run the job, capture        │  201   │ 1. X-Job-Token ok? no->401 │
│ of the job directly      │        │    stdout + stderr (UTF-8)     │        │ 2. [job:<slug>]? no -> 404 │
└──────────────────────────┘        │ 2. POST result, 3 tries,       │        │ 3. fields valid? no -> 400 │
                                    │    5 s apart, 15 s timeout     │        │ 4. record_job_run() -> 201 │
                                    │ 3. all failed? -> write        │        └─────────────┬──────────────┘
                                    │    report_errors.log           │                      │ INSERT
                                    │ 4. exit with the JOB's code    │                      ▼
                                    └────────────────────────────────┘        ┌────────────────────────────┐
                                                                              │ data.db · job_runs         │
                                                                              │ exit_code, duration,       │
                                                                              │ host, output_tail (8000)   │
                                                                              └─────────────┬──────────────┘
                                                                                            │ derive_status()
                                                                                            ▼
                                                                              ┌────────────────────────────┐
                                                                              │ Jobs view + /jobs/<slug>   │
                                                                              │                            │
                                                                              │ never   no report yet      │
                                                                              │ overdue > expect_every     │
                                                                              │         + grace            │
                                                                              │ failed  exit_code != 0     │
                                                                              │ ok      otherwise          │
                                                                              └────────────────────────────┘
```

## 6. Startup

What happens when `python app.py` runs.

```text
┌──────────────────────────┐        ┌────────────────────────────────────┐
│ python app.py            │───────▶│ Module load (app.py)               │
│ (started by hand or by   │ import │                                    │
│ a Task 'At startup')     │        │ 1. read .env, fill ${NAME}         │
└──────────────────────────┘        │    in config.ini                   │
                                    │ 2. jobs.load_jobs()   [job:*]      │
                                    │ 3. runner.load_processes()         │
                                    │                       [process:*]  │
                                    │ 4. groups.load_order()             │
                                    └─────────────────┬──────────────────┘
                                                      │ main()
                                                      ▼
                                    ┌────────────────────────────────────┐
                                    │ main()                             │
                                    │                                    │
                                    │ 1. db.init_db() (create tables)    │
                                    │ 2. sample_mode? -> seed demo data  │
                                    │ 3. print which links got a Start   │
                                    │    button, warn on unmatched slug  │
                                    │ 4. start APScheduler               │
                                    │ 5. app.run(0.0.0.0, 8090)          │
                                    └────────────────────────────────────┘
```
