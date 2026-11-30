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
2. Chart: one line per seller + dashed PA average; weekly average (Mon–Sun)
   by default, daily toggle.
3. Table: weeks as rows, sellers as columns, newest first, cheapest highlighted.
4. Footer: per-seller last-updated date and link.

**Backfill (one-time, ~6 months back from 2026-11-30):**
- EIA PA weekly history.
- Wayback Machine snapshots of seller pages, shown as separate "archived"
  dots, not joined into the daily lines.
- A handful of manually recorded prices (Oct–Nov 2026).

**Stack:** Python scraper, static HTML + Chart.js.

## Status

- [x] Step 1: scraper (`scrape.py`), all six sellers working
- [x] Step 2: manual backfill prices (`source=manual` rows)
- [x] Step 3: EIA (`update_eia.py` -> `data/eia_pa.csv`) + Wayback
  backfill (`backfill_wayback.py`, `source=archive` rows)
- [ ] Step 4: page
- [ ] Step 5: GitHub Action (daily cron; run fails after 3 straight
  failed days per seller so GitHub emails) + enable Pages; confirm
  failure-email notifications are on in GitHub settings
