# Link Watch

**Hi-Tech Apparel's systems on one page: every system laid out as on the Digital Hub, which ones are up right now, and short links that count each visit.**

<p>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask 3" src="https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-single%20file%20db-003B57?logo=sqlite&logoColor=white">
  <img alt="263 tests passing" src="https://img.shields.io/badge/tests-263%20passing-success">
  <img alt="4 languages" src="https://img.shields.io/badge/languages-th%20%C2%B7%20en%20%C2%B7%20vi%20%C2%B7%20zh-B41717">
  <img alt="Runs fully on-premises" src="https://img.shields.io/badge/runs-fully%20on--premises-0A7EA4">
</p>

Built for the IT team at **Hi-Tech Apparel**. It lists the company's 60 systems, checks every one that
has a link on a timer (every hour by default), and hands out `/go/` short links that count each click.
It runs on your own server with no internet and no login, is view-only, and reads in Thai, English,
Vietnamese or Chinese.

<img src="docs/images/dashboard.png" alt="The dashboard, headed HI-Tech Digital Hub, with the sidebar on the left: Dashboard and Favorites under Apps, Requests related to you with a red count and Your Systems under For you, How to build under Guide, then the language picker and the signed-in name; 25 of 26 apps online with the down app named in red, a health donut, the search bar with Type, Area, Stage and Department filters, and one box per area, each with an orange icon, its app count and a green status pill" width="900">

## What it does

- **Health at a glance:** how many systems are online, a health donut, and a red tag and red card header per down system.
- **Every system as a Hub card:** what it does, its departments, type, stage and site, and where it opens.
- **Find a system fast:** click an area for its cards in a pop-up, or search with four filters, Type, Area, Stage and Department.
- **Short links that count:** share `/go/<name>`; each click is recorded, then the visitor is forwarded.
- **A sidebar on the left:** your favourites, Task Tracker requests and systems, and how to build one; it folds to icons.
- **Nothing to install on the client:** plain HTML and CSS, bundled fonts, one SQLite file.

## Pages

| Page | What it shows | Data from |
|---|---|---|
| **Dashboard** `/` | *HI-Tech Digital Hub*: status, the donut, one box per area (its cards open in a pop-up), search and filters | `data.db` (links and health checks) |
| **How to build** `/new-system` | How a new system goes from request to production, S0 to S5 | Copied from the Digital Hub |
| **Requests related to you** `/requests` | Task Tracker requests of your department or raised by you, and whose turn it is | Mock snapshot in `task_tracker.py` (later the Task Tracker) |
| **Your Systems** `/your-systems` | The systems you work in, as cards, with search and a Type filter: a demo list, the same for everyone | `[your_systems]` in `config.ini` (later AD) |
| **Favorites** `/?fav=1` | Only the systems you starred | Your browser |
| **Short link** `/go/<slug>` | Counts the click, then forwards to the system | `data.db` |

## Screenshots

<table>
  <tr>
    <td><img src="docs/images/area-popup.png" alt="The Quality area open in a pop-up over the dimmed dashboard: one card per system with description, departments, type, stage and site tags, a similar tool and an Open link, and a close button" width="440"><br><sub><b>An area's cards, in a pop-up</b></sub></td>
    <td><img src="docs/images/filters.png" alt="Stage and Department filters set, outlined in orange, with a Filtered by bar and 9 matching cards, the sidebar on the left" width="440"><br><sub><b>Search and filters</b></sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/sidebar-folded.png" alt="The sidebar folded to a strip of icons, Requests related to you still showing its red count, beside the dashboard's area boxes, each with an icon and a status pill; Machines and equipment is red with 1 down and 3 online" width="440"><br><sub><b>The sidebar, folded to icons</b></sub></td>
    <td><img src="docs/images/requests.png" alt="Requests related to you for Merchandise, lit in the sidebar: counts of what needs your input, and one card per request with a four-step progress bar" width="440"><br><sub><b>Requests related to you</b></sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/how-to-build.png" alt="How a new system gets built: a two-lane flow from S0 Registered to S5 Production, and one card per stage" width="440"><br><sub><b>How a new system gets built</b></sub></td>
    <td><img src="docs/images/your-systems.png" alt="Your Systems: a search bar and Type filter over the demo list of two systems, Hitech Platform and Task Tracker" width="440"><br><sub><b>Your Systems</b></sub></td>
  </tr>
</table>

## Running it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:8090**. Settings, the Windows service, deploying and updating are in the
[developer guide](docs/DEVELOPER-GUIDE.md). Systems are rows in the `links` table of `data.db`, and IT
edits them there ([how](docs/DEVELOPER-GUIDE.md#how-to-add-and-check-a-link)); the page changes nothing.

> **Good to know.** The dashboard must stay running for short links to work; on the server it is the
> Windows service `pck-dashboard`. It does not start the systems it watches. Clicks are counted only
> through the short link, and the page no longer shows them: they are read from `data.db`. The
> requests on **Requests related to you** are a snapshot from 4 Dec 2026, not live, and the name at the
> bottom of the sidebar is a mockup until the main web's login is connected.

## Documentation

- **[Developer guide](docs/DEVELOPER-GUIDE.md):** adding systems, every card field, the sidebar, requests, settings, deploying, the service, internals, troubleshooting.
- **[Diagram Flow](docs/Diagram%20Flow.md):** box-and-arrow diagrams: the overview, a short-link click, health checks, requests, the sidebar, startup.

---

<sub>Internal tool for HI-TECH APPAREL · `data.db` holds every system, click and health check and is
excluded by `.gitignore`. Back it up by copying that one file.</sub>
