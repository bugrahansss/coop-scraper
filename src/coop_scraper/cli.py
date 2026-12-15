"""Command line entry point.

    coop-scraper category "https://www.coop.ch/de/lebensmittel/getraenke/kaffee/c/m_0274" -f csv -o coffee.csv
    coop-scraper product "https://www.coop.ch/de/…/p/3030643" [URL ...]
    coop-scraper product -i coffee.csv --limit 10 -f csv -o details.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import List, Optional

from . import __version__
from .client import TOKEN_ENV, ScrapeError, CoopScraper
from .parser import DETAIL_FIELDS, PRODUCT_FIELDS, PageError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="coop-scraper", description="Scrape coop.ch category and product pages into JSON or CSV.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("category", help="Products of a category URL")
    c.add_argument("url", help="A coop.ch category URL (/c/<code>), with any filters set on the site")
    c.add_argument("--max-products", type=int, default=0, help="Stop after this many products (0 = all)")
    c.add_argument("--max-pages", type=int, default=20, help="Most pages to read (60 products, 1 credit each)")

    p = sub.add_parser("product", help="Details for /p/ product URLs")
    p.add_argument("ids", nargs="*")
    p.add_argument("-i", "--input", help="CSV with a 'url' column, or a text file with one per line")
    p.add_argument("--limit", type=int, default=0)

    for s in (c, p):
        s.add_argument("-t", "--token", help=f"Scrape.do API token (default: ${TOKEN_ENV})")
        s.add_argument("--delay", type=float, default=5.0, help="Seconds between requests (robots.txt asks for 5)")
        s.add_argument("-f", "--format", choices=("json", "csv"), default="json")
        s.add_argument("-o", "--output", help="Write to this file instead of stdout")
    return parser


def _read_ids(args) -> List[str]:
    ids = list(args.ids)
    if args.input:
        with open(args.input, encoding="utf-8", newline="") as handle:
            if args.input.endswith(".csv"):
                for row in csv.DictReader(handle):
                    ids.append(row.get("url") or "")
            else:
                ids.extend(line.strip() for line in handle if line.strip() and not line.startswith("#"))
    ids = [i for i in ids if i]
    return ids[: args.limit] if args.limit else ids


def _write(rows, fields, fmt, stream) -> None:
    if fmt == "csv":
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            r = dict(r)
            if isinstance(r.get("information"), dict):
                r["information"] = json.dumps(r["information"], ensure_ascii=False)
            writer.writerow(r)
    else:
        json.dump(rows, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        scraper = CoopScraper(token=args.token, delay=args.delay)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    rows: List[dict] = []
    failures = 0
    if args.command == "category":
        fields = PRODUCT_FIELDS
        try:
            for row in scraper.iter_category(args.url, max_products=args.max_products, max_pages=args.max_pages):
                rows.append(row)
        except (ScrapeError, PageError, ValueError) as exc:
            failures += 1
            print(exc, file=sys.stderr)
    else:
        fields = DETAIL_FIELDS
        for ref in _read_ids(args):
            try:
                rows.append(scraper.product(ref))
            except (ScrapeError, PageError, ValueError) as exc:
                failures += 1
                print(f"{ref}: {exc}", file=sys.stderr)
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="") as handle:
            _write(rows, fields, args.format, handle)
    else:
        _write(rows, fields, args.format, sys.stdout)
    print(f"{len(rows)} rows, {scraper.requests} requests", file=sys.stderr)
    return 1 if failures and not rows else 0


if __name__ == "__main__":
    sys.exit(main())
