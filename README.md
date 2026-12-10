# Heating Oil Prices

Tracks the posted **150-gallon heating oil price** from six dealers that
deliver to Zionsville, PA (18092), and publishes it as a phone-friendly page
on GitHub Pages.

## Plan

**Sellers** (each scraped from its own website / order page):

| Seller | Price source |
|---|---|
| Green Acres Fuel & HVAC | `greenacresfuel.com` JSON endpoint (`admin-ajax.php?action=gafp_tiers`, zip 18092, 150–399 tier) |
| Victory Fuel Company | `myvictoryfuel.com` homepage HTML ("150+ Gallons") |
| Harned Durham Energy | oilheatingonline.com order page, `clientid=1960` |
| Oil Discounters | oilheatingonline.com order page, `clientid=1980` |
| GreenWorks DiscountOil | `discountoil.com` homepage HTML (flat price) |
| Reichenbach's | oilheatingonline.com order page, `clientid=1915` (150–299 tier) |

**Benchmark:** EIA weekly Pennsylvania residential heating oil price
(no-key data download), shown as a dashed line on its own chart below the
sellers. Published Oct–Mar only.

**Collection:** the scrape workflow runs every 15 minutes, started by an
external cron-job.org job (see Operations). Raw daily readings are committed
to a CSV in this repo (git history is the backup).

**Failure alerting:** if any seller fails 3 days in a row the workflow run
fails, which triggers GitHub's failure email. The page shows each seller's
last-updated date.

**Page (GitHub Pages, phone-first):**
1. Banner: "Last updated: <date, time>" (latest successful scrape run, read
   from the GitHub API in the browser), cheapest price and seller, difference
   vs. PA average, next two cheapest.
2. Chart: one line per seller, y axis fit tightly to the visible prices;
   PA average on its own shorter chart below, same dates. Daily / Weekly (Mon–Sun
   average) / Monthly views, default Daily; default ranges 45 days / 3 months /
   12 months, adjustable. `#weekly` and `#monthly` URLs open those views.
3. Table: one row per day/week/month (matches the view), sellers as columns,
   newest first, cheapest highlighted.
4. Footer: per-seller last-updated date and link.
5. Live refresh: while the tab is visible the page re-checks the data files
   every 5 minutes (and when the tab regains focus) and redraws in place if
   they changed, keeping the current view. With Pages caching, new prices
   appear about 5-15 minutes after the scrape that found them.

**Backfill:**
- EIA PA weekly history (full series back to 1990).
- A handful of manually recorded prices (Oct–Nov 2026).
- Wayback Machine snapshots were tried, but only isolated June 2026 points
  existed; they were dropped as visually misleading.

**Stack:** Python (stdlib only) scraper, static HTML with a hand-drawn SVG chart.

## Status

- [x] Step 1: scraper (`scrape.py`), all six sellers working
- [x] Step 2: manual backfill prices (`source=manual` rows)
- [x] Step 3: EIA (`update_eia.py` -> `data/eia_pa.csv`)
- [x] Step 4: page (`index.html`)
- [x] Step 5: `.github/workflows/scrape.yml` (started every 15 min by cron-job.org, GitHub cron every 3 h as backup;
  site redeploys only when data changes; fails after
  3 straight failed days per seller so GitHub emails) and
  `.github/workflows/pages.yml` (deploys on push and after each scrape)

Live site: https://rmgallagher.github.io/heating-oil-prices/

## Operations

**How runs are triggered**
- Main: a cron-job.org job (owner's account) POSTs to
  `https://api.github.com/repos/RMGallagher/heating-oil-prices/actions/workflows/scrape.yml/dispatches`
  every 15 minutes, body `{"ref":"main"}`, headers
  `Accept: application/vnd.github+json`, `Content-Type: application/json`,
  `Authorization: Bearer <token>`.
- The token is a GitHub fine-grained PAT named "cron-job.org trigger":
  this repo only, Actions read/write. **It expires 2027-03-10.** To renew:
  GitHub → Settings → Developer settings → Fine-grained tokens →
  "cron-job.org trigger" → Regenerate, then paste `Bearer <new token>` into
  the cron-job.org job's Authorization header (Edit → Advanced → Headers).
- Backup: the workflow's own GitHub cron (`37 */3 * * *`). GitHub's
  scheduler is best-effort and skipped most runs when it was the only
  trigger, which is why the external job exists.
- Manual: `gh workflow run scrape.yml` (or Actions → Scrape prices → Run
  workflow).

**Data rules**
- A row's date is the Eastern-time date when the run actually executes; a
  delayed run after midnight counts for the new day.
- Each successful run replaces that seller's `scrape` row for the date; a
  seller that fails keeps its earlier price for the day.
- `data/status.json` counts failed *days* per seller; 3 in a row makes the
  run fail (GitHub emails the owner).
- The workflow commits only when data changes, and `pages.yml` redeploys only
  after a scrape that committed (or on any push to main).

**Files**
- `scrape.py` (sellers + parsers; `--dry-run`, `--parse SELLER FILE`),
  `update_eia.py`, `index.html` (whole site, no build step),
  `data/prices.csv`, `data/eia_pa.csv`, `data/status.json`.
