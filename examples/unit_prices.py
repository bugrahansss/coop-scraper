"""Read a category and rank it by price per 100 g, then open the cheapest product.

    SCRAPEDO_TOKEN=... python examples/unit_prices.py "https://www.coop.ch/de/lebensmittel/getraenke/kaffee/c/m_0274"
"""

import statistics
import sys

from coop_scraper import CoopScraper

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.coop.ch/de/lebensmittel/getraenke/kaffee/c/m_0274"
coop = CoopScraper()

products = coop.category(url)
per_100g = [p for p in products if p["unit"] == "100g" and p["unit_price"] and p["unit_price"] < 100]  # skip typos
print(f"{len(products)} products, {len(per_100g)} priced per 100 g, median CHF {statistics.median(p['unit_price'] for p in per_100g):.2f}")

for p in sorted(per_100g, key=lambda p: p["unit_price"])[:5]:
    print(f"CHF {p['unit_price']:>5.2f}/100g  CHF {p['price']:>6.2f}  {p['brand']}: {p['name']}")

cheapest = min(per_100g, key=lambda p: p["unit_price"])
detail = coop.product(cheapest["url"])
print(detail["gtin"], detail["availability"], detail["country"])
print(f"{coop.requests} requests", file=sys.stderr)
