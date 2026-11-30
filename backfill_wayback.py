#!/usr/bin/env python3
"""One-time backfill of 150-gallon prices from Internet Archive snapshots.

Looks up Wayback Machine captures (FROM..TO) of each seller's own price
page and of cheapestoil.com's Lehigh County page, parses them, and writes
source=archive rows into data/prices.csv (replacing earlier archive rows).
A seller's own page wins over cheapestoil for the same day.

    python3 backfill_wayback.py [FROM] [TO]     # dates as YYYYMMDD
"""

import re
import sys
import time
import urllib.request

import scrape

FROM, TO = (sys.argv[1:3] if len(sys.argv) > 2 else ("20260601", "20261130"))

# (url pattern for CDX, parser) -- the seller's own pages
OWN_PAGES = [
    ("www.myvictoryfuel.com/", "victory"),
    ("www.discountoil.com/", "greenworks"),
    ("oilheatingonline.com/online/heatingoil/index.php?clientid=1960",
     "harned_durham"),
    ("oilheatingonline.com/online/heatingoil/index.php?clientid=1980",
     "oil_discounters"),
    ("oilheatingonline.com/online/heatingoil/index.php?clientid=1915",
     "reichenbachs"),
]
CHEAPESTOIL = "www.cheapestoil.com/Pennsylvania/Lehigh"
CO_NAMES = {
    "Green Acres Fuel": "green_acres",
    "Victory Fuel": "victory",
    "Harned Durham Energy": "harned_durham",
    "Oil Discounters": "oil_discounters",
    "GreenWorks DiscountOil": "greenworks",
    "Reichenbach": "reichenbachs",
}


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": scrape.UA})
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5)


def captures(pattern):
    q = (f"https://web.archive.org/cdx/search/cdx?url={pattern}"
         f"&from={FROM}&to={TO}&filter=statuscode:200&fl=timestamp,original"
         f"&collapse=timestamp:8")
    return [line.split(" ", 1) for line in get(q).split("\n") if line.strip()]


def snapshot(ts, original):
    return get(f"https://web.archive.org/web/{ts}id_/{original}")


def parse_cheapestoil(raw):
    """{seller_id: 150-gal price} from a cheapestoil county page."""
    t = scrape.page_text(raw)
    out = {}
    for name, sid in CO_NAMES.items():
        m = re.search(re.escape(name) + r".{0,250}?Updated.{0,40}?"
                      r"\$(\d\.\d{2,3}) \(Total \$([\d,]+\.\d\d)\*\)", t)
        if m:
            price = float(m[1])
            total = float(m[2].replace(",", ""))
            if abs(total - price * 150) < 0.02:   # first column is 150 gal
                out[sid] = price
    return out


def main():
    found = {}   # (date, seller) -> (price, note, priority)

    def add(ts, sid, price, via, prio):
        date = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
        note = f"wayback {ts}" + (f" via {via}" if via else "")
        if (date, sid) not in found or prio < found[(date, sid)][2]:
            found[(date, sid)] = (price, note, prio)

    for pattern, sid in OWN_PAGES:
        for ts, original in captures(pattern):
            try:
                price = scrape.SELLERS[sid]["parse"](snapshot(ts, original))
                add(ts, sid, price, "", 0)
            except Exception as e:
                print(f"skip {sid} {ts}: {e}")

    for ts, original in captures(CHEAPESTOIL):
        for sid, price in parse_cheapestoil(snapshot(ts, original)).items():
            add(ts, sid, price, "cheapestoil.com", 1)

    rows = [r for r in scrape.load_rows() if r["source"] != "archive"]
    for (date, sid), (price, note, _) in sorted(found.items()):
        rows.append(dict(date=date, seller=sid, price=f"{price:.3f}",
                         source="archive", note=note))
        print(date, sid, price, note)
    scrape.save_rows(rows)
    print(f"{len(found)} archive rows written")


if __name__ == "__main__":
    main()
