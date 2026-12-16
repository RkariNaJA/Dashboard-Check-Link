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
You share:                 http://SERVERNAME:7090/go/hr-form
                                        |
                                        v   (dashboard counts the click)
User instantly lands on:   http://SERVERNAME:5000/   (your real app)
```

1. You add a link in the dashboard → it creates a short link like
   `http://SERVERNAME:7090/go/hr-form`
2. You share the **short link** with users (email, Teams, intranet page)
3. Every click is counted (clicks + unique people by IP address), then the
   user is instantly forwarded to the real destination
4. Separately, the dashboard **pings every destination every 5 minutes** to
   show Online / Down status and response time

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

Then open **http://localhost:7090** in your browser.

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
4. Click **Add link**, then press **Copy** next to the new short link and
   share it with your users

The destination does not have to be on the dashboard's own server: any
machine the **dashboard server** can reach works, because the health check
is sent from there, not from your PC. Test it from the server first; see
**"Apps on other servers"** under *This deployment*.

### Check a link
Open the **Dashboard** page. The top says how many apps are up, e.g.
**24 of 26 apps online.**, with a donut and four cards (online, down, clicks
today, clicks total). Below it is one card per **group**; a group with a down
app is lit red. Click a group to open its apps (click it again to close) —
the page stays where you were scrolled. Each app's tile shows:

| On the tile | Meaning |
|---|---|
| **Status** | 🟢 Online / 🔴 Down (checked every `check_interval_minutes`, 30 by default), and when it was last checked |
| **Response** | How fast the link answered (milliseconds) |
| **Today** | Clicks today / how many different people today |
| **Total** | All-time clicks / all-time different people |
| **Clicks, 14 days** | Small chart of clicks per day (hover a bar for the number) |
| **Start / Restart** | Only when the link has a start command (see below) |

Click a tile (or its name) for the **detail pop-up**: the short link with
**Copy**, uptime, the last 48 health checks, clicks per day and the recent
check results. A pop-up can be shared — `http://SERVERNAME:7090/#detail-3`
opens link 3's pop-up directly.

The **Links | Jobs** switch at the top shows the scheduled jobs instead. Jobs
are set up with `[job:...]` sections in `config.ini` — the "SCHEDULED JOBS"
comments there walk through adding one. The jobs we monitor, and how to
monitor a task that runs on your own PC, are in **"Scheduled jobs"** under
*This deployment*.

The page refreshes itself every minute, but never while a pop-up is open.
Press **Check now** to force an immediate health check.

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
name on the dashboard. `http://SERVERNAME:7090/go/my-app` → the slug is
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

The dashboard uses **port 7090** by default (set in `config.ini`):

```ini
[server]
host = 0.0.0.0
port = 7090
```

### Is the port free? (before starting)
Open PowerShell on the machine and run:

```powershell
netstat -ano | findstr :7090
```

- **No output** → the port is free, you are good.
- **Lines with `LISTENING`** → something already uses that port. The last
  number on the line is the process ID; to see which program it is:

  ```powershell
  Get-Process -Id <that number>
  ```

  Then either close that program or pick another port (e.g. `7091`) in
  `config.ini` and restart the dashboard.

> Note: port **8080 is already used by another Python app on the
> development PC** — that is why this project uses 7090.

### After changing the port
- Restart the dashboard: `Restart-Service pck-dashboard` (Administrator
  PowerShell). On a PC where it is not a service: `Ctrl+C`, then
  `python app.py` again
- **All short links change too** (they contain the port!), so only change
  the port before you start sharing links with users
- Tell the team the new address: `http://SERVERNAME:<new port>`

### Can't reach it from another PC?
If `http://SERVERNAME:7090` doesn't open from a colleague's machine, Windows
Firewall on the server is probably blocking it. Allow the port (run as
Administrator on the server):

```powershell
New-NetFirewallRule -DisplayName "Link Watch Dashboard" -Direction Inbound -Protocol TCP -LocalPort 7090 -Action Allow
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
6. Team opens `http://SERVERNAME:7090`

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

and for `config.ini`, **paste any new settings into the server's existing
file** rather than replacing it. Then restart the dashboard — Python does not
pick up new code while it is running:

```powershell
Restart-Service pck-dashboard      # Administrator PowerShell
```

> `requirements.txt` has not changed since the first release, so there is
> normally no need to run `pip install` again.

> **Copy the whole `static\` folder, not single files** — including its
> `vendor\` and `fonts\` sub-folders. The look is split across five
> stylesheets (`tokens.css`, `style.css`, `components.css`, `detail.css`,
> `motion.css`), plus `motion.js` and `vendor\gsap.min.js` for the movement.
> If a stylesheet is missing the pages still load but look broken (plain text,
> no cards); if `gsap.min.js` is missing the background still moves but the
> Links/Jobs switch and the first-visit animation are skipped. Either is the
> symptom to look for if the dashboard looks wrong after an update.
>
> **Templates are read once, at start.** After copying new `templates\`,
> restart the dashboard — until then it keeps serving the old pages, while
> new CSS shows at once. A page that looks half-old-half-new means exactly
> that. If one browser still shows the old look after a restart, press
> **Ctrl+F5** there.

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
starts it, and checks that port 7090 answers. If a half-made `pck-dashboard`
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
| Browser | `http://192.168.1.92:7090` | The dashboard loads |
| Log | `Get-Content "logs\dashboard-service.log" -Tail 20` | Recent `GET ... 200` lines, no tracebacks |

### Day to day

| Task | How (Administrator PowerShell) |
|---|---|
| After editing the code or `config.ini` | `Restart-Service pck-dashboard` |
| Stop / start | `Stop-Service pck-dashboard` / `Start-Service pck-dashboard` |
| See every setting | `C:\Tools\nssm\nssm.exe edit pck-dashboard` (opens a settings window) |

> **Do not run `py app.py` by hand any more** while the service is running.
> Do not expect a "port in use" error to warn you, either: Windows can let
> the second copy take port 7090 as well, and then both copies answer
> requests. That happened from 10 to 16 Dec 2026. A copy started by hand in
> an RDP terminal ran alongside the service, so a `config.ini` change and a
> service restart did not reach the copy that was answering. To run the
> dashboard in a terminal for debugging, `Stop-Service pck-dashboard` first,
> and start the service again when you are done.
>
> Before restarting, check that the service's Python is the only thing on
> the port. The owner's parent should be `nssm.exe`:
>
> ```powershell
> Get-NetTCPConnection -LocalPort 7090 -State Listen | ForEach-Object {
>   $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)"
>   $parent = (Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)").Name
>   "$($p.ProcessId)  $($p.CommandLine)  parent=$parent"
> }
> ```
>
> **If `Restart-Service` hangs at "Waiting for service ... to stop"**, the
> service is stuck in *Stop Pending*. Stop the NSSM process with
> `Stop-Process -Id (Get-CimInstance Win32_Service -Filter "Name='pck-dashboard'").ProcessId -Force`,
> then run `Start-Service pck-dashboard`. The apps started from the Start
> buttons keep running.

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

**Server:** `192.168.1.92` · dashboard on port **7090** →
`http://192.168.1.92:7090`

| Link (name) | Short link | Port | Started by | Where |
|---|---|---|---|---|
| Forming Box | `/go/forming-box` | 5174 | `npm run dev` | `D:\All Project for PCK\Forming Box File\src` |
| Barcode Label Check | `/go/barcode-label-check` | 5177 | `npm run dev` | `D:\All Project for PCK\Compare PDF Barcode and EXCEL\react-app` |
| Label Converter Excel | `/go/label-converter` | 5178 | `npm run dev` | `D:\All Project for PCK\Make Excel to Excel\src` |
| BOM Query Web | `/go/bom-query-web` | 8000 | `python -m uvicorn main:app --port 8000` | `D:\All Project for PCK\BOM Query Web\src` |
| PPS, ACS, WISDOM | `/go/pps-acs-wisdom-compare` | 8080 (+ backend 5001) | `py .\serve.py` **+** `py -m http.server 8080 --directory dist` | `D:\All Project for PCK\PPS,ACS,WISDOM\DashBoard` (backend) and `D:\All Project for PCK\PPS,ACS,WISDOM\DashBoard\frontend` (frontend) |
| PO-Tracking | `/go/po-tracking` | 9000 | `py -m uvicorn main:app --app-dir src --host 0.0.0.0 --port 9000` | `D:\All Project for PCK\All_PO_Purchasing` |
| PO-RM-Tracking | `/go/po-rm-tracking` | 9010 | `py -m uvicorn app.main:app --host 0.0.0.0 --port 9010` | `D:\All Project for PCK\PO-RM-Tracking-Application_Pporn\backend` |
| Web-Tracking-MyTask | `/go/web-tracking-task` | 9040 | `py -m uvicorn src.app:app --host 192.168.1.92 --port 9040` | `D:\All Project for PCK\Web-Tracking` |
| OMNI-Receive-Web | `/go/omni-receive-web` | 9070 | `py .\src\app.py` | `D:\All Project for PCK\OMNI-Receive-Web` |
| News Forum | `/go/news-forum` | 8770 | — | Runs on the owner's **local PC**, not this server. Its link is `127.0.0.1`, so it only works for the owner and the server's health check always reports it Down |
| GE Dashboard | `/go/ge-dashboard` | 3001 | — (not started by the dashboard) | Runs on **another server**, `hig0091mcp01` (192.168.99.211). Link: `http://hig0091mcp01:3001/`, group **ETC**. Health check only, no Start button. Added 2026-12-15 |

The dashboard itself runs from `D:\All Project for PCK\DashBoard Check link`
and is deliberately absent from the table — since 2026-11-30 it runs as the
Windows service **`pck-dashboard`** and starts by itself at boot (see
**"Running as a Windows service (NSSM)"**).

### Apps on other servers

A link can point at an app on another machine, like GE Dashboard on
`hig0091mcp01`. What matters is whether the **dashboard server**
(`HIG0091DW02`, 192.168.1.92) can reach it. Your PC being able to open it
proves nothing, because the two are on different networks. Checked
2026-12-15: the server reaches the `192.168.99.x` network.

Before adding such a link, test the app's port **from the server**. On the
server (RDP) run:

```powershell
Test-NetConnection hig0091mcp01 -Port 3001
```

Or run the same test from your own PC without RDP, over remote PowerShell.
Use the server's **name**; its IP address is refused:

```powershell
Invoke-Command -ComputerName HIG0091DW02.hi-group.local -ScriptBlock {
  Test-NetConnection hig0091mcp01 -Port 3001
}
```

- `TcpTestSucceeded : True`: add it as a normal link on **Manage links**
- `False`: the server cannot reach it, so a link would always show Down.
  If it is a scheduled job, have it report in with `report.py` instead
  (see the "SCHEDULED JOBS" comments in `config.ini`); that only needs the
  other machine to reach the dashboard

### Scheduled jobs

These jobs are listed in the **server's** `config.ini` and show in the Jobs
view at `http://192.168.1.92:7090/?view=jobs`:

| Job | Slug | Runs on | Task Scheduler task | Expected |
|---|---|---|---|---|
| Excel BOM Compare (FLOW4) | `excel-bom-compare` | 192.168.99.209 | — | every 24h, 2h grace |
| Bot PO AX Check | `bot-po-ax-check` | Owner's PC, `0091-CHAYODOM-K` | **Bot PO AX check - Daily 1400**: runs `bot_po_check.py` through `report.py` | daily at 14:00 (24h, 2h grace) |
| Outlook Mail Watcher | `outlook-mail-watcher` | Owner's PC, `0091-CHAYODOM-K` | **Outlook Mail Watcher - check**, every 30 minutes: runs `check_running.py mail_watch.py` through `report.py` | every 30m, 15m grace |

The Mail Watcher itself is started at log-on by a different task,
**Outlook Mail Watcher (backup)**, and runs all day. It never finishes, so it
cannot report a finished run. The "check" task reports whether it is still
alive instead:
- **Passing:** it is running.
- **Failed:** it has died.
- **Overdue:** no report arrived, usually because the PC is off or nobody is
  logged on.

The two PC jobs reported to a copy of the dashboard on the owner's PC
(`127.0.0.1:7090`) until **16 Dec 2026**, when they were moved to the server.
Their earlier runs stayed in the PC's `data.db`. The repo's `config.ini`
still lists them, with the host taken from `JOBS_PC_HOST` in `.env`, for
running the dashboard on the PC. Nothing reports there any more.

#### Monitoring a task that runs on your PC

The server never connects to your PC. Your task sends its result to the
server after each run, so all your PC needs is to reach
`http://192.168.1.92:7090`. You don't need a firewall rule on your PC or
admin rights on it.

1. **On the server**, add a section to
   `D:\All Project for PCK\DashBoard Check link\config.ini`:

   ```ini
   [job:my-job]
   name         = My Job
   expect_every = 24h
   grace        = 2h
   host         = 0091-CHAYODOM-K
   ```

   Write `host` out in full. The server has no `.env`, so `${...}` values
   do not work there. Then run `Restart-Service pck-dashboard`, but check
   for a hand-started copy first (see **"Day to day"**). Until the server
   reads the new section, it rejects that job's reports with 404.
2. **On your PC**, change the task's action so it runs the job through
   `report.py`, which sends the result to the server:

   ```text
   Program:   C:\Users\chayodom.k\AppData\Local\Programs\Python\Python313\pythonw.exe
   Arguments: "...\DashBoard Check link\reporter\report.py" my-job --url http://192.168.1.92:7090
              -- "<the program the task ran before>" "<its arguments>"
   ```

   The slug must match the `[job:...]` name exactly.
3. **Test it:** right-click the task → **Run** (or
   `Start-ScheduledTask -TaskName "..."`), then open
   `http://192.168.1.92:7090/jobs/my-job`. You should see a run with your
   PC's name and the job's output.

If a run never appears, check `report_errors.log` in the task's **Start in**
folder. `report.py` writes there when it cannot reach the dashboard. A failed
report never changes the job's own exit code.

The tasks run **only when the owner is logged on**. A job that is due while
the PC is off or locked out shows **Overdue**. That is intended.

#### Known issue: the Mail Watcher check shows Failed under Task Scheduler (16 Dec 2026)

When Task Scheduler runs `check_running.py`, PowerShell's `Get-CimInstance`
fails with `Not enough memory resources are available` (`0x8007000e`). The
check then exits with code 2, and the job's page shows
`could not list processes: #< CLIXML ...`. The same command works when it
is run by hand, including through `pythonw.exe`, so `mail_watch.py` may well
be running while the card says Failed. To check by hand:

```powershell
python reporter\check_running.py mail_watch.py   # "mail_watch.py is running (pid ...)"
```

Not fixed yet. Two possible fixes to try:
- Raise the task's priority from 7 (below normal) to normal.
- Have `check_running.py` list processes without WMI.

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
curl -s http://192.168.1.92:5176/ | findstr /i "<title>"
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
| `[server] port` | Port of the dashboard **and** of every short link | `7090` |
| `[health] check_interval_minutes` | How often every link is pinged. One pass is **sequential**, so allow `timeout_seconds` per unreachable link | `30` |
| `[health] timeout_seconds` | How long to wait before calling a link Down | `10` |
| `[health] ssl_verify` | `false` accepts self-signed internal certificates | `false` |
| `[app] sample_mode` | `true` = create demo links/history **when the database is empty**. Set `false` on the server. Turning it off does not delete demo data already in `data.db` | `true` |
| `[process:<name>] link` | The `/go/<slug>` name of the link this app is behind | — |
| `[process:<name>] command` | Exactly what you would type in the terminal to start it | — |
| `[process:<name>] cwd` | The folder to run that command in | — |
| `[jobs] token` | Shared secret that `report.py --token` must send as `X-Job-Token`. Blank = accept reports without one | blank |
| `[job:<slug>] name` | Name shown on the job card | the slug |
| `[job:<slug>] expect_every` | How often the job should report: `30m`, `6h`, `24h`, `7d` | — (required) |
| `[job:<slug>] grace` | How late a report may be before the job shows Overdue | `1h` |
| `[job:<slug>] host` | Shown on the card only. The dashboard never connects to it | blank |

A `[process:...]` section missing any of the three keys is ignored, with a
message at startup saying which section was skipped. See **"Start buttons"**
above for the full explanation. A `[job:...]` section with a missing or
unreadable `expect_every` or `grace` is skipped the same way, with a
`[jobs] ignoring ...` line.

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
http://SERVER:7090/go/hr-form      <- this address BELONGS to the dashboard,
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

The status check is separate: a timer wakes up every 5 minutes and simply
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
| **GSAP 3.12** *(bundled: `static/vendor/gsap.min.js`)* | Times the choreographed parts of the motion: the Links/Jobs switch (spin, blur, orbs flying in and out, the colour change) and the first-visit entrance (donut drawing in, numbers counting up) | Small, dependable animation library; its standard licence allows use in an internal tool. Saved into the project, not loaded from a CDN |

No JavaScript framework, no internet CDNs, no external services — the pages
are HTML + CSS, plus a little plain JavaScript (the Copy button, the
pop-ups, the minute reload, and `motion.js`), so everything works on a server
with **no internet access**. That rule covers the rest too: the Geist fonts
are in `static/fonts/`, GSAP is in `static/vendor/`, and the browser tab icon
is written into the page itself, so a page never waits on something it
cannot reach.

> **Updating GSAP** (rarely needed): download `gsap.min.js` of the new version
> on a PC with internet, from two different CDNs (e.g. cdnjs and jsDelivr),
> check the two files are byte-for-byte identical, and replace
> `static/vendor/gsap.min.js`. Keep the licence comment at the top.

### The styling and motion (`static/`)

`templates/base.html` loads five stylesheets in this order. The order
matters: a later file wins over an earlier one, and `motion.css` comes last
on purpose.

| File | Holds | Change it when |
|---|---|---|
| `tokens.css` | Colours, the glass surface tints, spacing steps, corner radii, shadows | You want to **recolour** or reshape the dashboard |
| `style.css` | The page frame: the sticky glass header, each page's hero, glass cards, form fields, pill buttons, flash messages, footer, the job page's terminal window, the "link not found" card | You are changing a control or the page frame |
| `components.css` | The dashboard's data: the Links \| Jobs switch, the hero (big count, donut, figure cards), group cards with their rings, app and job tiles, tables, status pills | You are changing how the numbers are displayed |
| `detail.css` | The app pop-up (dashboard only) | You are changing the pop-up |
| `motion.css` | The moving layer only: the lit background, its colour per view, bubbles, orbs, tiles leaning on hover, the donut floating, the entrance | You are changing how the movement looks |

What moves, and when, is decided by `static/motion.js`, which uses the
bundled `static/vendor/gsap.min.js` for the timed sequences.

The look is **always dark** — a "control room" of see-through glass cards on
a glowing indigo field. There is no light theme and it does not follow the
Windows theme setting; that is deliberate.

**To change a colour, start in `tokens.css`.** Almost every rule points at a
token like `var(--accent)`, so one edit there reaches every page. The places
that hold colours of their own:

| Where | What it colours |
|---|---|
| `motion.css` (the `body` block) **and** `THEMES` in `motion.js` | The background field per view: indigo for Links, violet for Jobs, warm when something is down. Keep the two in step — the CSS paints the page, the JS fades between them during the Links/Jobs switch |
| `COLORS` in `motion.js` | The orbs (same green / red / grey as the status tokens) |
| `<linearGradient id="lw-bar">` in `templates/dashboard.html` | The bars of the 14-day charts (today's bar uses `lw-bar-today`) |
| `templates/base.html`: the header's `<svg class="brand-mark">` (`#5E5CF0`), the `%235E5CF0` inside the `rel="icon"` line, and `<meta name="theme-color">` | The logo in the header, the same mark as the browser-tab icon (a `#` is written `%23` there), and the browser's own bar on mobile. The logo colours sit outside the tokens because an icon has to be readable before any stylesheet loads |

#### How the motion works

| Piece | What it does |
|---|---|
| **The field** | A fixed layer (`.lw-fx`, first thing in `<body>`) painted with one radial light. `dashboard.html` sets `lw-links` / `lw-jobs` and `has-alert` (any app down, any job failed or overdue) on `<body>`, and the colour follows |
| **Status orbs** | One glass sphere per link (Links view) or job (Jobs view), read from the page — green online, red and pulsing down, grey waiting. At most 12, down ones first. Each floats around its home (`FG_SLOTS` in `motion.js`, as % of the window) and is pushed away when the pointer comes within 400px. Small indigo/violet orbs (`BG_SLOTS`) float behind them. Hidden below 1100px wide, where there is no free space for them |
| **Bubbles** | A new one every 400 ms, at most 25 on screen, each removed when it reaches the top |
| **The donut** | Floats up and down, and tilts toward the mouse |
| **Tiles** | A group card or app tile lifts and leans a few degrees toward the mouse on hover |
| **Links ↔ Jobs** | The orbs fly into the middle, the donut spins and blurs and the colour changes; then the other view loads and plays the second half — orbs burst back out, the donut spins to a stop. The hand-over between the two pages is a `sessionStorage` flag (`lwSwitch`) |
| **First visit** | On the first page of a browser session the donut draws itself and the numbers count up (`lwSeen` remembers it). The minute reload and Start / Restart never replay it |
| **Opening a group** | Its tiles rise in one after another, and the orbs pulse once |

**Only the dashboard moves.** Manage links, Edit and a job's page keep the
coloured field but run no orbs, bubbles or animation loop — they are places to
type and read.

**Built to stay smooth without a graphics card** (an RDP session, an old
office PC): one animation loop for the whole page, paused while the tab is
hidden; orbs move by transform only; nothing behind the moving orbs is
blurred — only the header, the nav pills and the pop-up use a frosted blur,
and they are small or appear one at a time.

**Turning it off:**

- **For one person:** Windows *Settings → Accessibility → Visual effects →
  Animation effects* off. The browser passes that on, and nothing on the page
  moves (the colours stay).
- **For everyone:** delete the two `<script>` lines at the bottom of
  `templates/base.html` (`vendor/gsap.min.js` and `motion.js`) **and** the
  "Motion gate" `<script>` in its `<head>` — that one hides the headline for
  the entrance, and without `motion.js` it would stay hidden for 4 seconds on
  a first visit. Restart the dashboard. Every page keeps working.

**Tuning** — all in `static/motion.js` unless noted:

| To change | Edit |
|---|---|
| Where the orbs float | `FG_SLOTS` / `BG_SLOTS` — `[left %, top %, size px]` |
| How strongly they dodge the pointer | `400` (radius) and `-80` (strength) in `frame()` |
| How many bubbles | the `400` ms in `start()` and the `25` cap in `bubble()` |
| The field colours | `THEMES` here **and** the `body` block in `motion.css` |
| Speed of the Links/Jobs switch | the `duration` values in the `.view-toggle` click handler and in `arrive()` |

#### Small screens and other page behaviour

Below 900px wide the dashboard hero stacks into one column, and **tables**
(Manage links, a job's runs) stop being tables: each row becomes its own
card. That works because every `<td>` in `templates/manage.html` and
`templates/job_detail.html` carries a `data-label="..."` attribute — on a
narrow screen CSS prints that label beside the value, since the real column
headings are hidden. **If you add a column, give its cells a `data-label`
too**, or it will lose its heading on phones. (App and job tiles are cards
already and need nothing.)

Opening or closing a group, and Start / Restart / Check now, all reload the
dashboard. A small script at the bottom of `dashboard.html` remembers the
scroll position just before (`lwScrollY` in `sessionStorage`) and returns to
it, so the page does not jump back to the top.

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
| `links` | one tracked link (name, short name, destination, enabled) | the list you manage |
| `daily_hits` | "link X was clicked N times by IP Y on day Z" | clicks today/total, **people** counts (unique IPs), the 14-day chart |
| `checks` | one health check result (ok?, HTTP code, milliseconds) | Online/Down status + response time (kept 30 days) |
| `job_runs` | one report from a scheduled job (start, finish, exit code, host, end of its output) | the Jobs view and each job's page (kept 90 days). Runs are stored in the `data.db` of the dashboard that **received** them, so moving a job to another dashboard starts its history from zero |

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
| `jobs.py` | Scheduled jobs: reads the `[job:...]` sections and works out Passing / Failed / Overdue |
| `reporter/report.py` | Copied to (or run on) the machine that runs a job. Runs the job and reports the result to the dashboard. Standard library only |
| `reporter/check_running.py` | For a job that never finishes: exit 0 if a given script is still running, 1 if not. Run through `report.py` on a timer |
| `sample_data.py` | Demo data for local testing only |
| `config.ini` | All settings (port, intervals, sample mode, start commands, scheduled jobs) |
| `data.db` | The database file — **this is your data; back it up** |
| `logs/` | What each started app printed — created on the first Start — plus `dashboard-service.log`, the dashboard's own output when it runs as a service. Not backed up |
| `install-service.ps1` | Installs (or with `-Uninstall`, removes) the `pck-dashboard` Windows service with NSSM. Run as Administrator |
| `tests/` | `python -m pytest tests/` — the launcher tests start real processes |
| `templates/` | The web pages (Jinja2): `base.html` frame, `dashboard.html` (with `_jobs.html` for the Jobs view and `_link_detail.html` for the pop-up), `manage.html`, `edit.html`, `job_detail.html`, `missing.html` |
| `static/` | The look — `tokens.css` (colours, surfaces, corners), `style.css` (frame, cards, forms, buttons), `components.css` (hero, donut, groups, tiles, tables), `detail.css` (pop-up), `motion.css` + `motion.js` (the movement), `vendor/gsap.min.js` (animation library), `fonts/` (Geist) |
| `docs/images/` | The README screenshots, taken with the demo links |
| `README.md` | GitHub landing page — what the dashboard is, for anyone |
| `docs/DEVELOPER-GUIDE.md` | this file — setup, deployment, settings, internals |

**Backup** = copy `data.db` somewhere safe (links, click history, and check
history are all inside this one file).

## Troubleshooting

| Problem | Fix |
|---|---|
| Page doesn't open | Is the service running? `Get-Service pck-dashboard`. If it is Stopped, start it (`Start-Service pck-dashboard`, as Administrator) and read `logs\dashboard-service.log` |
| Service won't start / stops right away | Usually the account password changed — update it (see "The account" under **Running as a Windows service**). Otherwise the reason is at the bottom of `logs\dashboard-service.log` |
| Service says Running but the page doesn't open | Read `logs\dashboard-service.log` for a Python error, and check nothing else holds port 7090 (`netstat -ano \| findstr :7090`) |
| "Port already in use" when running `py app.py` by hand | The service is already running the dashboard. Use the service, or `Stop-Service pck-dashboard` first to debug in a terminal |
| A `config.ini` change does not show after `Restart-Service` | A copy started by hand may also be on port 7090 and answering with the old settings. Windows does not always refuse the second copy. Find it with the command under **"Day to day"** and stop it |
| `Restart-Service pck-dashboard` hangs at "Waiting for service ... to stop" | The service is stuck in *Stop Pending*. Stop its `nssm.exe` process, then run `Start-Service pck-dashboard` (see **"Day to day"**) |
| A job shows **Overdue** but the task did run | The report did not arrive. Read `report_errors.log` in the task's **Start in** folder. Check the task's `--url` (the server is `http://192.168.1.92:7090`, not `127.0.0.1`), and check that the slug matches a `[job:...]` section on the **server**. An unknown slug gets 404 |
| Outlook Mail Watcher shows **Failed** with `could not list processes` | Known issue: WMI refuses the process lookup under Task Scheduler (`0x8007000e`). See **"Scheduled jobs"** |
| Restarting the service killed all the apps | `AppKillProcessTree` is not `0`. Check with `C:\Tools\nssm\nssm.exe get pck-dashboard AppKillProcessTree`; set it with `... set pck-dashboard AppKillProcessTree 0`. Needs NSSM 2.24-101 or later |
| "Port already in use" error at start | See "How to check and change the port" above |
| Link shows Down but works in browser | The server pings the **destination URL** directly — make sure that URL is reachable *from the server itself*, not only from your PC. How to test: **"Apps on other servers"** |
| Clicks not increasing | Users are probably opening the destination directly instead of the short `/go/` link |
| Works on server, not from other PCs | Open the firewall port (command above) |
| **No Start button on a link** | The slug in `config.ini` must match the link's `/go/...` name exactly. Restart the dashboard and read the `[runner]` lines — a mismatch is named there |
| **The dashboard still looks old (or half old, half new) after an update** | The templates are read once at start — restart the dashboard (`Restart-Service pck-dashboard`). If one browser still shows the old look, press **Ctrl+F5** there |
| **Nothing moves on one PC** | That PC has Windows *Animation effects* turned off (Settings → Accessibility → Visual effects). This is on purpose — the page respects it. If nothing moves on *any* PC, check `static\vendor\gsap.min.js` and `static\motion.js` were copied |
| **No Start buttons at all, and no "Start all down"** | There are no `[process:...]` sections in `config.ini`. On the server, check with `findstr /C:"[process:" config.ini` |
| **Says "Started" but the link stays Down** | The app was launched but did not come up. Open `logs\<name>.log` — the reason is at the bottom |
| **"already online - left it alone"** | Something is already answering on that address. That is the guard doing its job; it will not launch a second copy |
| **Demo links still showing after `sample_mode = false`** | The flag only stops *new* seeding; it never deletes. Remove the demo links on **Manage links** — deleting a link also removes its clicks and check history — or delete `data.db` to start clean |
| **A link is Down but the app is definitely running** | Check the **port** first: `python -c "import socket;s=socket.socket();s.settimeout(2);print(s.connect_ex(('SERVER-IP',PORT))==0)"`. `True` means something is listening and the URL is wrong; `False` means nothing is there. For Vite apps the port is the usual culprit |
| **Status looks wrong right after a restart** | Checks run sequentially and a dead link costs `timeout_seconds` each, so a full pass can take ~40s. Until it finishes you are seeing the *previous* pass. Click **Check now**, or wait a full pass before concluding anything |
| **A Vite app starts but the link is still Down** | If its usual port was taken, Vite quietly moves to the next one, so the saved link no longer matches. `logs\<name>.log` shows the port it actually chose — update the link, then pin the port with `strictPort` (see "Start buttons") so it cannot drift again |
