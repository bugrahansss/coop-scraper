# coop-scraper

[![PyPI](https://img.shields.io/pypi/v/coop-scraper)](https://pypi.org/project/coop-scraper/)
[![Python](https://img.shields.io/pypi/pyversions/coop-scraper)](https://pypi.org/project/coop-scraper/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A Python scraper for [coop.ch](https://www.coop.ch), the online shop of Coop, Switzerland's second-largest supermarket chain. Two jobs:

- **Categories:** every product of a category URL with price, old price and percent off, pack size, unit price (per 100 g, per piece or per portion), rating and review count, "online only" offers and the category path.
- **Product pages:** GTIN, availability, country of production, description, usage notes and article number.

Output as Python dicts, JSON or CSV.

```bash
pip install coop-scraper
```

## Why a plain request fails

coop.ch runs DataDome. A plain request gets a 403 and a "Please enable JS and disable any ad blocker" challenge page:

| Request | Result |
| --- | --- |
| `requests.get(...)` | 403, DataDome challenge page (767 bytes) |
| Scrape.do, default | 200, the full server-rendered page (about 0.8 MB) in 2 to 4 seconds |

Pages are fetched through the [Scrape.do](https://scrape.do/?utm_source=github&utm_medium=readme&utm_campaign=coop-scraper) API: 1 credit per page, no browser rendering and no residential IPs needed. You need a Scrape.do API token; the free plan includes 1,000 credits a month.

## Where the data is

A category page carries its product tiles as JSON inside an HTML attribute: `data-pagecontent-json='…'`, HTML-escaped. Unescape it and parse it, and the anchor named `productTile` holds `elements`, one dict per product: title, brand, `price`, `saving` (the old price when the product is on promotion), `priceContextPrice` and `priceContextAmount` (the unit price and its unit), `ratingValue`, `ratingAmount` and `udoCat` (the category path). Banner tiles sit in the same list and are skipped.

A product page carries a schema.org `Product` block (JSON-LD) with GTIN, price, availability and rating, plus a "Produktinformation" table with the country of production, description, usage notes and article number.

## Paging

`?page=N&pageSize=60` returns 60 products per request; the pagination links give the last page. Coffee (345 products) took 6 requests, 6 credits. coop.ch's robots.txt asks for a 5-second crawl delay, which is the default here, and disallows search pages and `?sort=` / `?text=` URLs: those parameters are dropped before any request is sent.

## Quick start

```python
from coop_scraper import CoopScraper

coop = CoopScraper(token="YOUR_SCRAPEDO_TOKEN")  # or set SCRAPEDO_TOKEN

coffee = coop.category("https://www.coop.ch/de/lebensmittel/getraenke/kaffee/c/m_0274")
for p in coffee[:3]:
    print(p["brand"], p["name"], p["price"], p["unit_price"], p["unit"], p["rating"])

detail = coop.product(coffee[0]["url"])
print(detail["gtin"], detail["availability"], detail["country"])
```

### Command line

```bash
export SCRAPEDO_TOKEN=your_token

coop-scraper category "https://www.coop.ch/de/lebensmittel/getraenke/kaffee/c/m_0274" -f csv -o coffee.csv
coop-scraper category "https://www.coop.ch/de/lebensmittel/milchprodukte-eier/c/m_0055" --max-products 120 -f csv -o dairy.csv
coop-scraper product -i coffee.csv --limit 10 -f csv -o details.csv
```

`category` takes any category URL (`/c/<code>`). `product` takes full `/p/` URLs and reads the `url` column of the category CSV, so the commands chain.

### Output

Category row (from the fictional test page in [`tests/fixtures`](tests/fixtures/category_page1.html)):

```json
{
  "product_id": "900000",
  "name": "Examplewerk Example Coffee 0",
  "brand": "Examplewerk",
  "price": 7.5,
  "old_price": 10.0,
  "on_sale": true,
  "percent_off": 25,
  "quantity": "500g",
  "unit_price": 1.5,
  "unit": "100g",
  "rating": 4.5,
  "review_count": 12,
  "online_only": true,
  "category_path": "lebensmittel > example > example-coffee",
  "url": "https://www.coop.ch/de/lebensmittel/example/example-coffee/examplewerk-coffee-0/p/900000",
  "image_url": "https://www.coop.ch/img/produkte/310_310/RGB/900000_001.jpg"
}
```

Product page (fictional):

```json
{
  "product_id": "900000",
  "name": "Examplewerk Example Coffee 0",
  "brand": "Examplewerk",
  "gtin": "0000000000000",
  "price": 9.9,
  "currency": "CHF",
  "availability": "InStock",
  "rating": 4.5,
  "review_count": 12,
  "country": "Example Land",
  "description": "Example roast.\n500g.",
  "usage": "A fictional coffee for tests.",
  "article_number": "900000"
}
```

Unit prices are passed through as coop.ch publishes them. Compare rows with the same `unit` only (`100g`, `1ST` per piece, `1POR` per portion), and sanity-check outliers: a pack size typed as `0.05g` turns into a unit price of thousands of francs. A product with no reviews has `rating: null`, not 0. The scraper does not collect review texts or reviewer details.

## Using it responsibly

The scraper only requests category and product pages that robots.txt allows, with the 5-second crawl delay it asks for. Read coop.ch's terms of use before any commercial or large-scale use, and keep volumes modest. This is not legal advice.

## Run it at scale with Scrape.do

Every category or product page is one Scrape.do call at 1 credit: no proxy pool to run, no DataDome to work around, no browser to host. 1,000 free credits cover about 1,000 pages, up to 60,000 products from category pages. [Get 1000 free credits and start scraping with Scrape.do](https://dashboard.scrape.do/sign-up?utm_source=github&utm_medium=readme&utm_campaign=coop-scraper).

Also: [Apify actor](https://apify.com/scrapedo/coop-scraper) (no code) · [Hugging Face Space](https://huggingface.co/spaces/bugrahans/coop-scraper) (demo).

## License

MIT
