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
(no-key data download), shown as a dashed line. Published Oct–Mar only.

**Collection:** GitHub Actions cron, once daily mid-morning Eastern. Raw daily
readings committed to a CSV in this repo (git history is the backup).

**Failure alerting:** if any seller fails 3 days in a row the workflow run
fails, which triggers GitHub's failure email. The page shows each seller's
last-updated date.

**Page (GitHub Pages, phone-first):**
1. "Cheapest today" banner: seller, price, difference vs. PA average.
2. Chart: one line per seller, y axis fit tightly to the visible prices;
   PA average on its own shorter chart below, same dates. Daily / Weekly (Mon–Sun
   average) / Monthly views, default Daily; default ranges 45 days / 3 months /
   12 months, adjustable. `#weekly` and `#monthly` URLs open those views.
3. Table: weeks as rows, sellers as columns, newest first, cheapest highlighted.
4. Footer: per-seller last-updated date and link.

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
