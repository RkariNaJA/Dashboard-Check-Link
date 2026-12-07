# Link Watch

**Hi-Tech Apparel's systems on one page: every system laid out as on the Digital Hub, which ones are up right now, and short links that count each visit.**

<p>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask 3" src="https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-single%20file%20db-003B57?logo=sqlite&logoColor=white">
  <img alt="255 tests passing" src="https://img.shields.io/badge/tests-255%20passing-success">
  <img alt="4 languages" src="https://img.shields.io/badge/languages-th%20%C2%B7%20en%20%C2%B7%20vi%20%C2%B7%20zh-B41717">
  <img alt="Runs fully on-premises" src="https://img.shields.io/badge/runs-fully%20on--premises-0A7EA4">
</p>

Built for the IT team at **Hi-Tech Apparel**. It lists the company's 60 systems, checks every one that
has a link on a timer (30 minutes by default), and hands out `/go/` short links that count each click.
It runs on your own server with no internet and no login, is view-only, and reads in Thai, English,
Vietnamese or Chinese.

<img src="docs/images/dashboard.png" alt="The dashboard, headed HI-Tech Digital Hub: the top bar with Dashboard, the Menu, the language picker and the signed-in name; 24 of 26 apps online with the two down apps named in red, a health donut, the search bar with Type, Area, Stage and Department filters, and one box per area" width="900">

## What it does

- **Health at a glance:** how many systems are online, a health donut, and a red tag and red card header per down system.
- **Every system as a Hub card:** what it does, its departments, type, stage and site, and where it opens.
- **Find a system fast:** search plus four filters, Type, Area, Stage and Department, that work together.
- **Short links that count:** share `/go/<name>`; each click is recorded, then the visitor is forwarded.
- **A Menu for you:** your Task Tracker requests, your systems, your favourites and how to build a system, top right.
- **Nothing to install on the client:** plain HTML and CSS, bundled fonts, one SQLite file.

## Pages

| Page | What it shows | Data from |
|---|---|---|
| **Dashboard** `/` | *HI-Tech Digital Hub*: status, the donut, one box per area, the cards, search and filters | `data.db` (links and health checks) |
| **Menu → How to build** `/new-system` | How a new system goes from request to production, S0 to S5 | Copied from the Digital Hub |
| **Requests related to you** `/requests` | Task Tracker requests of your department or raised by you, and whose turn it is | Mock snapshot in `task_tracker.py` (later the Task Tracker) |
| **Your Systems** `/your-systems` | The systems you work in, as cards, with search and a Type filter: a demo list, the same for everyone | `[your_systems]` in `config.ini` (later AD) |
| **Menu → Favorites** | Only the systems you starred | Your browser |
| **Short link** `/go/<slug>` | Counts the click, then forwards to the system | `data.db` |

## Screenshots

<table>
  <tr>
    <td><img src="docs/images/cards.png" alt="An open area: one card per system with description, departments, type, stage and site tags, a similar tool and an Open link" width="440"><br><sub><b>An area's cards</b></sub></td>
    <td><img src="docs/images/filters.png" alt="Stage and Department filters set, outlined in orange, with a Filtered by bar and 9 matching cards" width="440"><br><sub><b>Search and filters</b></sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/menu.png" alt="The Menu open, with the language picker and the signed-in name to its right: Requests related to you with a count, Your Systems, Favorites and How to build" width="440"><br><sub><b>The Menu</b></sub></td>
    <td><img src="docs/images/requests.png" alt="Requests related to you for Merchandise: counts of what needs your input, and one card per request with a four-step progress bar" width="440"><br><sub><b>Requests related to you</b></sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/how-to-build.png" alt="How a new system gets built: a two-lane flow from S0 Registered to S5 Production, and one card per stage" width="440"><br><sub><b>How a new system gets built</b></sub></td>
    <td><img src="docs/images/your-systems.png" alt="Your Systems: a search bar and Type filter over the demo list, Task Tracker first with a red Down header, then Hitech Platform" width="440"><br><sub><b>Your Systems</b></sub></td>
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
> top right is a mockup until the main web's login is connected.

## Documentation

- **[Developer guide](docs/DEVELOPER-GUIDE.md):** adding systems, every card field, the Menu, requests, settings, deploying, the service, internals, troubleshooting.
- **[Diagram Flow](docs/Diagram%20Flow.md):** box-and-arrow diagrams: the overview, a short-link click, health checks, requests, the Menu, startup.

---

<sub>Internal tool for HI-TECH APPAREL · `data.db` holds every system, click and health check and is
excluded by `.gitignore`. Back it up by copying that one file.</sub>
