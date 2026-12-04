# Link Watch — Setup & Developer Guide

> The full guide: how to run it, add links, change the port, deploy to the server, every setting
> in `config.ini`, how the counting works inside, and troubleshooting. For a short overview of
> what the project is, see the **[README](../README.md)**.

A small web dashboard for the IT team that tracks **how many times each
internal link is used**, **how many people used it**, and whether each link
is **online or down** (with response time).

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

1. You add a link in the dashboard → it creates a short link like
   `http://SERVERNAME:8090/go/hr-form`
2. You share the **short link** with users (email, Teams, intranet page)
3. Every click is counted (clicks + unique people by IP address), then the
   user is instantly forwarded to the real destination
4. Separately, the dashboard **pings every destination on a timer** (every
   `check_interval_minutes`, 30 by default) to show Online / Down status and
   response time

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
> rid of demo data, delete the demo links on **Manage links** (deleting a
> link cascades to its clicks and check history), or delete `data.db` and
> start over.

---

## How to add and check a link

### Add a link
1. Open **Manage links** (top right)
2. Fill in **Name** (e.g. `HR Request Form`) and **Destination URL**
   (your real app, e.g. `http://SERVERNAME:5000/`)
3. *(Optional)* choose a **Short name** — otherwise it is made from the name
4. *(Optional)* pick a **Group**: the dashboard box it is shown under. Empty
   means **Other**.
5. *(Optional)* write a **Description**, one sentence on what the app is for
   (up to 200 characters), and an **Owner**, whom to call when it is down
   (up to 80 characters, e.g. `IT · ext. 123`). The description shows on the
   app's tile. The owner shows in its pop-up, and on the tile while the app
   is down. Both are searchable, and you can add or change them later with
   **Edit**.
6. Click **Add link**, then press **Copy** next to the new short link and
   share it with your users

### Check a link
Open the **Dashboard** page. The top says **HI-Tech Apparel System Status**,
then how many apps are online, with a red tag naming each app that is down.
Below the search bar is one box per group. Click a group to see a tile for
each of its apps:

| On the tile | Meaning |
|---|---|
| **Status** | 🟢 Online / 🔴 Down (checked every `check_interval_minutes`) |
| **☆ star** | Add it to your favorites (see below) |
| **Description** | What the app is for, if one was entered |
| **Contact** | The app's owner, shown only while it is down |
| **Response** | How fast the link answered (milliseconds) |
| **Today** | Clicks today / how many different people today |
| **Total** | All-time clicks / all-time different people |
| **14-day chart** | Clicks per day; today's bar is orange (hover a bar for the number) |
| **Time, top right** | When the last health check ran |

Click a tile for its **detail pop-up**: full description, owner, short link,
uptime and the recent health checks.

The page refreshes itself every minute. Press **Check now** to force an
immediate health check.

### Find an app: search and favorites
- **Search** — type in the search bar above the groups, or press `/`
  anywhere on the dashboard. Apps from **every** group are matched on
  name, description, group, owner and `/go/` short name, as you type. Each
  word must match, so `bom style` finds an app whose name says BOM and whose
  description says style. Press `Esc` to clear.
- **Favorites** — tap the **☆** on a tile (it turns orange), then click
  **★ Favorites** at the top right of the orange bar to see only your
  starred apps. Click it again to go back to the groups. The number on the
  button is how many you have starred.

Favorites are saved in **the browser**, not on the server: the app has no
login, so this gives everyone their own list. Two things follow from that.
A person's favorites do not follow them to another PC or browser, and
clearing the browser's site data removes them. They are stored under the
`localStorage` key `hta-link-watch-favorites` as a list of link ids, and a
deleted link's star is forgotten the next time the dashboard loads.

The search text and the Favorites view are kept in the address bar
(`?q=...`, `?fav=1`), so the minute reload keeps them, and a link to
`/?fav=1` opens straight into Favorites.

### Pause / Delete
- **Pause** — stops counting and health checks, but the short link **keeps
  forwarding**, so nobody's saved bookmark breaks. **Resume** turns it back on.
- **Delete** — removes the link **and all of its click history**.

---

## Start buttons — bringing the apps back after a reboot

When the server restarts, every internal app that was running in a terminal
goes down with it. Instead of opening a terminal for each one, you can give a
link a **start command**. It then gets a **Start** button next to its status,
and a **Start all down** button appears at the top of the dashboard.

```
Reboot  ->  the dashboard starts by itself   (Windows service "pck-dashboard")
        ->  click "Start all down"           (on the dashboard)
        ->  every other app comes back
```

### Telling the dashboard how to start an app

Add one `[process:<name>]` section per app at the bottom of `config.ini`:

```ini
[process:my-app]
link    = my-app
command = npm run dev
cwd     = D:\Path\To\my-app
```

| Key | Meaning |
|---|---|
| section name | any short name — it also names the log file (`logs\my-app.log`) |
| `link` | the `/go/<slug>` name of the link this app sits behind |
| `command` | exactly what you would type in the terminal |
| `cwd` | the folder you would type it in |

**Where to find the slug:** it is the `/go/...` line shown under each link
name on the dashboard. `http://SERVERNAME:8090/go/my-app` → the slug is
`my-app`. It must match **exactly**, or no button appears.

**Two processes behind one link** (a backend and a frontend): give both
sections the same `link`. One button starts both, in the order they appear
in the file.

```ini
[process:my-dashboard-backend]
link    = my-dashboard
command = py .\serve.py
cwd     = D:\Path\To\my-dashboard

[process:my-dashboard-frontend]
link    = my-dashboard
command = py -m http.server 8080 --directory dist
cwd     = D:\Path\To\my-dashboard\frontend
```

> The dashboard itself is deliberately **not** listed — it cannot start
> itself. It runs as the Windows service `pck-dashboard` instead, which
> Windows starts at boot (see **"Running as a Windows service (NSSM)"**).

**Pin the port of every Vite app you start this way.** `npm run dev` does not
guarantee a port: Vite takes 5173 if it is free and otherwise walks up to
5174, 5175, … So the port an app lands on depends on what else happened to
start first, and the link you saved in the dashboard silently stops matching
— the app is running fine but its row reads Down. Fix it in the app's own
`vite.config.js`, not here:

```js
export default { server: { port: 5174, strictPort: true } }
```

`strictPort` makes Vite **fail loudly** instead of drifting to another port,
which is what you want: a startup error in `logs\<name>.log` is far easier to
diagnose than a link that is mysteriously Down. Give each app its own port
and set the link's destination to that same port.

### What happens when you click Start

1. The dashboard pings that link **right now** to see whether it is already
   answering. If it is, it refuses and tells you so. This is what stops a
   second copy being launched to fight the first one for the same port.
2. Otherwise every process for that link is started, **detached** — so they
   keep running after you close the dashboard's terminal.
3. Everything each app prints is appended to `logs\<section name>.log`.
4. After a few seconds the link is checked again and the status updates.

An app that starts and then dies on its own is **not** reported as an error.
The health check is what tells you whether it really came up — and the log
file tells you why it did not.

> The status check is always **live**, never the last saved result. Right
> after a reboot the newest stored check is stale and still says "online",
> which would refuse to start exactly the apps this button exists for.

### Checking your configuration

Every time the dashboard starts, it reports what it found:

```
[runner] Start buttons for 3 link(s): my-app, my-dashboard, ...
```

If a slug in `config.ini` matches no link on the dashboard, it says so
instead of silently leaving the button out:

```
[runner] WARNING: config.ini has link = 'my-app', but no link on the
         dashboard uses that slug - no button for it
```

That warning is the usual explanation for a missing Start button.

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
4. Add your real links on **Manage links**. If any demo links are showing,
   delete them here — step 2 stops new demo data being created but does not
   remove demo data that already exists (see **How to run** above)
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
| `config.ini` | The server's copy has `sample_mode = false`, the real port, and your `[process:...]` sections |

So when updating, copy only the code:

```
app.py  collector.py  runner.py  db.py  templates\  static\
```

> **New database columns are added by themselves.** When an update adds a
> column (the link **Description** and **Owner** fields did), the dashboard
> adds it to the existing `data.db` the next time it starts. Links, clicks
> and check history are kept. Copying a backup of `data.db` first is still
> a good habit.

and for `config.ini`, **paste any new settings into the server's existing
file** rather than replacing it. Then restart the dashboard — Python does not
pick up new code while it is running:

```powershell
Restart-Service pck-dashboard      # Administrator PowerShell
```

> `requirements.txt` has not changed since the first release, so there is
> normally no need to run `pip install` again.

> **Copy the whole `static\` folder, not single files.** The styling is
> split across five stylesheets (`tokens.css`, `style.css`,
> `components.css`, `favorites.css`, `detail.css`), and the fonts live in
> `static\fonts\`. If a stylesheet is missing, the pages still load but
> lose part of their look. With no `tokens.css` at all, the result is plain
> black text on white. That is the symptom to look for if the dashboard
> suddenly looks unformatted after an update.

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

Either way, once the dashboard comes back on its own, the only thing left to
do after a reboot is click **Start all down** to bring the other apps up.

---

## Running as a Windows service (NSSM)

*Set up 2026-11-30.* The dashboard runs as the Windows service
**`pck-dashboard`**, managed by [NSSM](https://nssm.cc) (the "Non-Sucking
Service Manager"). Windows starts it at boot and NSSM restarts it if it
crashes — nobody has to open a terminal after a reboot any more.

**Only the dashboard is a service.** The other apps are still started from the
dashboard's **Start** buttons, exactly as before. Because the dashboard is
always up, it can always bring the rest back.

### Why this setup (and not Docker)

We looked at putting every project in Docker Compose first, and dropped it:

| Option | Why not |
|---|---|
| Docker Desktop | Not supported on Windows Server 2019 (and needs a paid licence at our size) |
| Linux containers on this server | The server is itself a **VMware VM with nested virtualization turned off**, so neither Hyper-V nor WSL2 can run |
| A separate Linux VM for Docker | Not available to us |
| Windows containers | Possible, but 3–5 GB images, no ready-made Python/Node images, and very little help online |
| Every app as its own NSSM service | Works, but the Start buttons already cover the apps — one service for the dashboard is simpler |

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

All of this is done by **`install-service.ps1`** in the project folder:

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
   cannot find it, and every app the dashboard starts would fail.
2. **The apps log in to SQL Server with Windows authentication.** Apps started
   by the dashboard inherit its account, so they connect as that user — just
   like when they were started from a terminal.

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
started**, too. The apps launched from the Start buttons are children of the
dashboard, so a plain `Restart-Service pck-dashboard` would take all of them
down with it. Setting `AppKillProcessTree` to `0` makes NSSM stop only the
dashboard and leave the apps running.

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

- Apps started from the Start buttons now run **under the service**: no
  console window appears on the desktop. Their output still goes to
  `logs\<name>.log`, as before.
- After a reboot the dashboard is back by itself, but the apps are **not** —
  click **Start all down**.
- If an app crashes, nothing restarts it automatically; its row turns Down and
  you click Start.

### Problems hit during the first install (2026-11-30)

| What happened | Cause | Fix (already in the script) |
|---|---|---|
| `Invalid parameter "AppKillProcessTree"` | The plain 2.24 `nssm.exe` was used | Use build 2.24-101; the script now refuses plain 2.24 before touching anything |
| The script crashed on NSSM's message, after already stopping the dashboard | Windows PowerShell 5.1 turns a native program's stderr into an error, and `$ErrorActionPreference = "Stop"` made that fatal. NSSM writes all its messages (in UTF-16) to stderr | NSSM calls now judge success by exit code only |
| Dashboard left down after the failed run | The old copy was stopped before the failure | Started it again by hand; the second run of the fixed script succeeded |

---

## This deployment (Hi-Tech Apparel)

Everything above is generic. This section records how *our* install is set
up. Links and click history live in `data.db`, which is **excluded by
`.gitignore`** — so a fresh clone starts with no links at all and this table
is the record of what to recreate.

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
| `[health] check_interval_minutes` | How often every link is pinged. One pass is **sequential**, so allow `timeout_seconds` per unreachable link | `30` |
| `[health] timeout_seconds` | How long to wait before calling a link Down | `10` |
| `[health] ssl_verify` | `false` accepts self-signed internal certificates | `false` |
| `[app] sample_mode` | `true` = create demo links/history **when the database is empty**. Set `false` on the server. Turning it off does not delete demo data already in `data.db` | `true` |
| `[process:<name>] link` | The `/go/<slug>` name of the link this app is behind | — |
| `[process:<name>] command` | Exactly what you would type in the terminal to start it | — |
| `[process:<name>] cwd` | The folder to run that command in | — |

A `[process:...]` section missing any of the three keys is ignored, with a
message at startup saying which section was skipped. See **"Start buttons"**
above for the full explanation.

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

The status check is separate: a timer wakes up every `check_interval_minutes` (30 by default) and simply
tries to open every destination URL itself (like a robot visitor), timing
how long the answer takes. Online = answered with a normal code, Down = an
error code or no answer within 10 seconds.

### Libraries used (and why)

| Library | Job in this project | Why this one |
|---|---|---|
| **Flask** | The web framework — serves the dashboard pages, the manage forms, and the `/go/...` redirect route | Small, simple, perfect for internal tools; one file is enough |
| **APScheduler** | The background timer that runs health checks on the `check_interval_minutes` schedule while the web app keeps serving pages | Runs inside the same process — no separate service or Task Scheduler entry needed for the checks |
| **requests** | Makes the health-check calls to each destination URL and measures response time | The standard way to make HTTP calls in Python. Configured with `trust_env=False` so checks go **directly** to your apps, never through the company proxy (a proxy would answer instead of the real link and fake the result) |
| **sqlite3** *(built into Python)* | The database — one file, `data.db` | Nothing to install or administer; a single file holds everything and is trivial to back up |
| **subprocess** *(built into Python)* | Starts the app behind a link when you click **Start** | Each app is launched through `cmd /c` (so both `py ...` and `npm ...` work the same way) and detached from the dashboard's console, so it keeps running after you close that terminal |
| **Jinja2** *(comes with Flask)* | Fills the HTML templates in `templates/` with live numbers | Standard Flask templating |

No JavaScript frameworks, no internet CDNs, no external services. The web
pages are plain HTML + CSS, plus a few small inline scripts: the Copy button,
the tile pop-ups and minute reload, and search and favorites. So everything
works on a server with **no internet access**. That rule covers the styling
too: the Geist fonts are bundled in `static/fonts/` (SIL Open Font License),
and the browser tab icon is written into the page itself rather than loaded
as a file, so a page never waits on something it cannot reach.

### The styling (`static/`)

The look is the **HI-Tech Apparel corporate theme**: white pages, an
orange-to-red brand bar along the top, and orange as the one accent colour
(buttons, links, the active tab, today's bar in each chart). Red on the page
is kept for **down**, and it always comes with a dot and a word, never colour
alone. Green means online.

The stylesheets are loaded in this order by `templates/base.html` (the
dashboard adds `detail.css`). The order matters: each one relies on the ones
before it.

| File | Holds | Change it when |
|---|---|---|
| `tokens.css` | Every colour, spacing step, corner radius and shadow, plus the bundled fonts | You want to **recolour** the dashboard |
| `style.css` | The page shell: brand bar, headings, cards, form fields, buttons, footer | You are changing a control or the page frame |
| `components.css` | The data parts: stat tiles, the health donut, tables, group boxes, app tiles, status pills, charts | You are changing how the numbers are displayed |
| `favorites.css` | The search bar, the ☆ on each tile, the **★ Favorites** button, and each link's description and owner | You are changing search, favorites or descriptions |
| `detail.css` | The app detail pop-up (dashboard only) | You are changing the pop-up |

**To change a colour, edit `tokens.css`.** The other files point at tokens
like `var(--accent)` instead of holding colours of their own, so one edit
there reaches every page. The brand colours are at the top of the file:

| Token | Used for |
|---|---|
| `--brand-orange`, `--brand-red`, `--brand-grad` | The brand bar's orange-to-red gradient, and the active tab underline |
| `--accent`, `--action` | Orange fills with white text on them: main buttons, the active Favorites count |
| `--accent-mark` | Orange text and lines on white: short links, hover states, today's chart bar |
| `--ok`, `--bad`, `--wait` | Online green, down red, not-checked-yet grey |

There is one theme only. The dashboard no longer switches to dark with
Windows.

The **one exception** is the logo. `templates/base.html` holds its colours
directly, because an icon has to be readable before any stylesheet has
loaded:

| In `base.html` | What it colours |
|---|---|
| the `<svg class="brand-mark">` (white plate, `#brand-g` gradient on the **HT** letters) | the mark in the brand bar |
| the `%23...` codes inside the `rel="icon"` line | the browser-tab icon: white **HT** on the orange-to-red gradient (a `#` is written `%23` inside that line) |
| `<meta name="theme-color">` | the browser's own bar colour on mobile |

The **HT** monogram is a stand-in, not the official company logo. To use the
real logo, replace the `<svg class="brand-mark">` in `base.html` with an
`<img>` of the logo file placed in `static/`, about 32 px high.

Below 900px wide the link table stops being a table: each row becomes its own
card. That works because every `<td>` in `templates/dashboard.html` and
`templates/manage.html` carries a `data-label="..."` attribute — on a narrow
screen CSS prints that label beside the value, since the real column headings
are hidden. **If you add a column, give its cells a `data-label` too**, or it
will lose its heading on phones.

### How one health-check pass runs

`collector.run_health_checks()` walks the enabled links **one at a time** in a
single loop — there is no concurrency. A link that answers costs a few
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

To force a complete pass immediately instead of waiting, either click
**Check now** on the dashboard, or run it synchronously:

```
python -c "import collector; collector.run_health_checks(10, False)"
```

Each ping uses a `requests` session with `trust_env = False` so the corporate
proxy is bypassed — a proxy would answer on the app's behalf and report a
healthy link that is actually down.

---

### The database (4 tables in `data.db`)

| Table | One row means | Used for |
|---|---|---|
| `links` | one tracked link (name, short name, destination, enabled, group, description, owner) | the list you manage, the group boxes and tiles |
| `daily_hits` | "link X was clicked N times by IP Y on day Z" | clicks today/total, **people** counts (unique IPs), the 14-day chart |
| `checks` | one health check result (ok?, HTTP code, milliseconds) | Online/Down status + response time (kept 30 days) |
| `job_runs` | one finished run of a scheduled job | the Jobs view (kept 90 days) |

`db.init_db()` runs on every start. It creates missing tables, and adds any
`links` column an older `data.db` is missing (`group_name`, `description`,
`owner`), so updating never needs a manual database step.

Favorites are **not** in the database: they live in each browser (see
"Find an app: search and favorites").

Storing clicks per **day + IP** (instead of one row per click) keeps the
database tiny forever, while still answering every question the dashboard
asks: total clicks (sum), unique people (count different IPs), and the
daily chart (group by day).

---

## Files

| File | What it is |
|---|---|
| `app.py` | The web app: pages, short-link redirect (`/go/...`), scheduler, Start buttons |
| `collector.py` | Health checks (ping every link, save status + speed) |
| `runner.py` | Starts the app behind a link — reads `[process:...]`, launches it detached |
| `db.py` | Database (SQLite) — tables and click recording |
| `sample_data.py` | Demo data for local testing only |
| `config.ini` | All settings (port, intervals, sample mode, start commands) |
| `data.db` | The database file — **this is your data; back it up** |
| `logs/` | What each started app printed — created on the first Start — plus `dashboard-service.log`, the dashboard's own output when it runs as a service. Not backed up |
| `install-service.ps1` | Installs (or with `-Uninstall`, removes) the `pck-dashboard` Windows service with NSSM. Run as Administrator |
| `tests/` | `python -m pytest tests/` — the launcher tests start real processes |
| `templates/` | The web pages (Jinja2): `base.html` frame (brand bar, Favorites button), `dashboard.html` (tiles, search and favorites script), `_link_detail.html` (the pop-up), `manage.html`, `edit.html`, `missing.html`, plus the Jobs pages |
| `static/` | The styling: `tokens.css` (theme colours), `style.css` (shell, forms, buttons), `components.css` (tiles, donut, tables, charts), `favorites.css` (search, stars, descriptions), `detail.css` (pop-up), and `fonts/` |
| `README.md` | GitHub landing page — what the dashboard is, for anyone |
| `docs/DEVELOPER-GUIDE.md` | this file — setup, deployment, settings, internals |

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
| **No Start button on a link** | The slug in `config.ini` must match the link's `/go/...` name exactly. Restart the dashboard and read the `[runner]` lines — a mismatch is named there |
| **No Start buttons at all, and no "Start all down"** | There are no `[process:...]` sections in `config.ini`. On the server, check with `findstr /C:"[process:" config.ini` |
| **Says "Started" but the link stays Down** | The app was launched but did not come up. Open `logs\<name>.log` — the reason is at the bottom |
| **"already online - left it alone"** | Something is already answering on that address. That is the guard doing its job; it will not launch a second copy |
| **Demo links still showing after `sample_mode = false`** | The flag only stops *new* seeding; it never deletes. Remove the demo links on **Manage links** — deleting a link also removes its clicks and check history — or delete `data.db` to start clean |
| **A link is Down but the app is definitely running** | Check the **port** first: `python -c "import socket;s=socket.socket();s.settimeout(2);print(s.connect_ex(('SERVER-IP',PORT))==0)"`. `True` means something is listening and the URL is wrong; `False` means nothing is there. For Vite apps the port is the usual culprit |
| **Status looks wrong right after a restart** | Checks run sequentially and a dead link costs `timeout_seconds` each, so a full pass can take ~40s. Until it finishes you are seeing the *previous* pass. Click **Check now**, or wait a full pass before concluding anything |
| **My favorites disappeared** | Favorites are kept in the browser, not on the server. They do not carry over to another PC or browser, and clearing the browser's site data or using a private window loses them. Star the apps again |
| **Search finds nothing** | Every word typed must match the app's name, description, group, owner or short name. Try fewer words, and check on **Manage links** that the app has not been deleted |
| **Description or Owner fields missing after an update** | The dashboard is still running the old code. Restart it (`Restart-Service pck-dashboard`); the database columns are added on start |
| **A Vite app starts but the link is still Down** | If its usual port was taken, Vite quietly moves to the next one, so the saved link no longer matches. `logs\<name>.log` shows the port it actually chose — update the link, then pin the port with `strictPort` (see "Start buttons") so it cannot drift again |
