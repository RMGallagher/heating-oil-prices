#!/usr/bin/env python3
"""Refresh data/eia_pa.csv: EIA weekly Pennsylvania No. 2 heating oil
residential price ($/gal). EIA publishes it October-March only.

Uses the public history page (no API key). Rewrites the whole file each
run; EIA occasionally revises recent weeks. Standard library only.
"""

import csv
import re
import sys
import urllib.request
from pathlib import Path

URL = ("https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx"
       "?n=PET&s=W_EPD2F_PRS_SPA_DPG&f=W")
OUT = Path(__file__).resolve().parent / "data" / "eia_pa.csv"


def parse(raw):
    rows = []
    for row in re.findall(r"(?s)<tr>\s*<td class='B6'>(.*?)</tr>", raw):
        year = re.search(r"(\d{4})-[A-Za-z]{3}", row)
        cells = re.findall(r"<td class='B[35]'>(.*?)</td>", row)
        for end, val in zip(cells[0::2], cells[1::2]):
            d = re.search(r"(\d\d)/(\d\d)", end)
            v = re.search(r"\d+\.\d+", val)
            if year and d and v:
                rows.append((f"{year[1]}-{d[1]}-{d[2]}", v[0]))
    return rows


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        rows = parse(resp.read().decode("utf-8", errors="replace"))
    if len(rows) < 500:  # full history is ~1,000+ weeks; guard bad parses
        sys.exit(f"EIA parse looks wrong: only {len(rows)} rows")
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["week_ending", "price"])
        w.writerows(sorted(rows))
    print(f"EIA: {len(rows)} weeks, latest {rows[-1][0]} ${rows[-1][1]}")


if __name__ == "__main__":
    main()
