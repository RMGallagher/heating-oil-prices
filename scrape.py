#!/usr/bin/env python3
"""Scrape today's 150-gallon heating oil price from each tracked seller.

Appends one row per successful seller to data/prices.csv (replacing any
earlier scrape row for the same date) and updates data/status.json with
per-seller failure streaks. Exits non-zero when any seller has failed
FAIL_LIMIT days in a row, so the GitHub Actions run fails and emails.

Standard library only.

    python3 scrape.py            # scrape and write data files
    python3 scrape.py --dry-run  # scrape and print, write nothing
    python3 scrape.py --parse SELLER FILE   # run one parser on a saved page
"""

import csv
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
PRICES_CSV = ROOT / "data" / "prices.csv"
STATUS_JSON = ROOT / "data" / "status.json"
FIELDS = ["date", "seller", "price", "source", "note"]
FAIL_LIMIT = 3
TZ = ZoneInfo("America/New_York")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
OHO = "https://oilheatingonline.com/online/heatingoil/index.php?clientid={}"
GA_TIERS = ("https://www.greenacresfuel.com/wp-admin/admin-ajax.php"
            "?action=gafp_tiers")


class ScrapeError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def fetch(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def page_text(raw):
    """Visible text of an HTML page, whitespace collapsed."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = t.replace("​", " ")
    return re.sub(r"\s+", " ", t)


def to_price(s):
    p = float(s.replace("$", "").strip())
    if not 1.0 <= p <= 10.0:
        raise ScrapeError(f"implausible price {p}")
    return p


# ---------------------------------------------------------------- parsers
# Each parser takes the raw response text and returns the 150-gal price.

def parse_green_acres(raw):
    data = json.loads(raw)
    for tier in data.get("tiers", []):
        m = re.match(r"(\d+)\s*-\s*(\d+)", tier["label"])
        if m and int(m[1]) <= 150 <= int(m[2]):
            return to_price(tier["display"])
    raise ScrapeError("no tier covering 150 gal")


def parse_victory(raw):
    t = page_text(raw)
    m = re.search(r"\$\s?(\d\.\d{2,3})\s*150\s*\+?\s*Gallons", t, re.I)
    if not m:
        if "Checking Your Request" in t:
            raise ScrapeError("blocked by bot-check page")
        raise ScrapeError("150+ gallon price not found")
    return to_price(m[1])


def parse_oho(raw):
    """oilheatingonline.com order page: '$4.399 150-299 gal.' tiers."""
    t = page_text(raw)
    block = re.search(r"Heating Oil Prices \(One-Time Order\)(.{0,400})", t)
    if not block:
        raise ScrapeError("price table not found")
    for price, lo, hi in re.findall(
            r"\$(\d\.\d{2,3})\s+(\d+)(?:-(\d+)|\+)\s*gal", block[1]):
        if int(lo) <= 150 and (not hi or 150 <= int(hi)):
            return to_price(price)
    raise ScrapeError("no tier covering 150 gal")


def parse_greenworks(raw):
    t = page_text(raw)
    m = re.search(r"Current Price Per Gallon \$\s?(\d\.\d{2,3})", t)
    if not m:
        raise ScrapeError("price not found")
    return to_price(m[1])


SELLERS = {
    "green_acres": dict(
        name="Green Acres Fuel", site="https://www.greenacresfuel.com/",
        fetch=lambda: fetch(GA_TIERS, {"zip": "18092"}),
        parse=parse_green_acres),
    "victory": dict(
        name="Victory Fuel", site="https://www.myvictoryfuel.com/",
        fetch=lambda: fetch("https://www.myvictoryfuel.com/"),
        parse=parse_victory),
    "harned_durham": dict(
        name="Harned Durham", site="https://www.harneddurhamenergy.com/",
        fetch=lambda: fetch(OHO.format(1960)), parse=parse_oho),
    "oil_discounters": dict(
        name="Oil Discounters", site="https://www.oildiscounters.com/",
        fetch=lambda: fetch(OHO.format(1980)), parse=parse_oho),
    "greenworks": dict(
        name="GreenWorks DiscountOil", site="https://www.discountoil.com/",
        fetch=lambda: fetch("https://www.discountoil.com/"),
        parse=parse_greenworks),
    "reichenbachs": dict(
        name="Reichenbach's", site="https://www.reichenbachs.com/",
        fetch=lambda: fetch(OHO.format(1915)), parse=parse_oho),
}


# ---------------------------------------------------------------- storage

def load_rows():
    if not PRICES_CSV.exists():
        return []
    with PRICES_CSV.open(newline="") as f:
        return list(csv.DictReader(f))


def save_rows(rows):
    PRICES_CSV.parent.mkdir(exist_ok=True)
    rows.sort(key=lambda r: (r["date"], r["seller"], r["source"]))
    with PRICES_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def load_status():
    if STATUS_JSON.exists():
        return json.loads(STATUS_JSON.read_text())
    return {}


# ---------------------------------------------------------------- main

def run(dry_run=False):
    today = datetime.now(TZ).date().isoformat()
    results = {}
    for sid, s in SELLERS.items():
        try:
            results[sid] = (s["parse"](s["fetch"]()), None)
        except Exception as e:  # network, parse, anything: record and go on
            results[sid] = (None, f"{type(e).__name__}: {e}")

    for sid, (price, err) in results.items():
        print(f"{sid:16} {price if price else 'FAIL  ' + err}")
    if dry_run:
        return 0

    rows = [r for r in load_rows()
            if not (r["date"] == today and r["source"] == "scrape"
                    and results.get(r["seller"], (None,))[0])]
    status = load_status()
    for sid, (price, err) in results.items():
        st = status.setdefault(sid, {"name": SELLERS[sid]["name"],
                                     "site": SELLERS[sid]["site"]})
        st["last_attempt"] = today
        if price:
            rows.append(dict(date=today, seller=sid, price=f"{price:.3f}",
                             source="scrape", note=""))
            st.update(last_success=today, last_price=price,
                      fail_streak=0, last_error=None)
        else:
            # count each failed day once, even if run several times a day
            if st.get("last_fail_day") != today:
                st["fail_streak"] = st.get("fail_streak", 0) + 1
            st.update(last_fail_day=today, last_error=err)
    save_rows(rows)
    STATUS_JSON.write_text(json.dumps(status, indent=2) + "\n")

    broken = [sid for sid, st in status.items()
              if st.get("fail_streak", 0) >= FAIL_LIMIT]
    if broken:
        print(f"FAILED {FAIL_LIMIT}+ days in a row: {', '.join(broken)}")
        return 1
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--parse"]:
        print(SELLERS[args[1]]["parse"](Path(args[2]).read_text(
            errors="replace")))
        sys.exit(0)
    sys.exit(run(dry_run="--dry-run" in args))
