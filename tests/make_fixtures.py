"""Write the fictional HTML fixtures the tests read.

The shapes follow coop.ch pages (product tiles as HTML-escaped JSON in
data-pagecontent-json, schema.org Product JSON-LD, a Produktinformation
table); every brand, product and number is invented.
"""

import html
import json
import os

HERE = os.path.join(os.path.dirname(__file__), "fixtures")


def tile(n, brand, price, saving=None, unit_price=None, unit="100g", rating=4.5, reviews=12, online=False):
    e = {
        "elementType": ".producttile.ProductTileSupermarketElement",
        "id": f"90000{n}",
        "href": f"/de/lebensmittel/example/example-coffee/examplewerk-coffee-{n}/p/90000{n}",
        "image": {"src": f"//www.coop.ch/img/produkte/155_155/RGB/90000{n}_001.jpg",
                  "srcset": [[f"//www.coop.ch/img/produkte/90_90/RGB/90000{n}_001.jpg", "90w"],
                             [f"//www.coop.ch/img/produkte/310_310/RGB/90000{n}_001.jpg", "310w"]]},
        "title": f"{brand} Example Coffee {n}",
        "brand": brand,
        "price": f"{price:.2f}",
        "currency": "CHF",
        "quantity": "500g",
        "ratingValue": rating,
        "ratingAmount": reviews,
        "udoCat": ["lebensmittel", "example", "example-coffee"],
    }
    if unit_price is not None:
        e.update(priceContextPrice=f"{unit_price:.2f}", priceContextAmount=unit, priceContext=f"{unit_price:.2f}/{unit}")
    if saving is not None:
        e.update(saving=f"{saving:.2f}", savingText="25%")
    if online:
        e["notice"] = {"tooltip": {"text": "<span>Aktion nur online gültig</span>"}}
    return e


def category(number, last, tiles):
    content = {"anchors": [
        {"anchor": "[data-product-container='CAT:x']", "name": "sellingBanner",
         "json": {"elements": [{"elementType": ".producttile.CrosssellingBannerElement", "title": "Example banner"}]}},
        {"anchor": "[data-product-container='CAT:x']", "name": "productTile",
         "json": {"elements": tiles, "context": "productList"}},
    ]}
    attr = html.escape(json.dumps(content), quote=True).replace("'", "&#x27;")
    pages = "".join(f'<a class="pagination__page" title="Seite {i}">{i}</a>' for i in range(1, last + 1) if i != number)
    return (f"<!doctype html><html><head><title>Example Coffee online kaufen | coop.ch</title></head><body>"
            f"<div data-pagecontent-json='{attr}'></div>"
            f'<div class="pagination"><span class="pagination__page pagination__current">{number}</span>{pages}</div>'
            f"</body></html>")


def product():
    ld = {"@context": "https://schema.org/", "@type": "Product", "productID": "900000",
          "name": "Examplewerk Example Coffee 0", "gtin13": "0000000000000",
          "brand": {"@type": "Thing", "name": "Examplewerk"},
          "image": ["https://www.coop.ch/img/produkte/310_310/RGB/900000_001.jpg"],
          "description": "Example roast.<br>500g.",
          "offers": {"@type": "Offer", "price": 9.9, "priceCurrency": "CHF", "availability": "http://schema.org/InStock",
                     "url": "https://www.coop.ch:443/lebensmittel/example/p/900000"},
          "aggregateRating": {"@type": "AggregateRating", "ratingValue": 4.5, "reviewCount": 12}}
    row = lambda t, c: (f'<div class="productInformation__row row"><h3 class="productInformation__title col-12">{t}</h3>'
                        f'<div class="productInformation__content col-12">{c}</div>\n</div>')
    info = (row("Produktionsland", "Example Land") + row("Beschreibung", "Example roast.<br/>500g.")
            + row("Verwendungshinweise", "A fictional coffee for tests.") + row("Artikelnummer", "900000"))
    return (f'<!doctype html><html><head><title>Example</title><script type="application/ld+json">{json.dumps(ld)}</script>'
            f'</head><body><div class="productInformation">{info}</div></body></html>')


BLOCKED = ('<html lang="en"><head><title>coop.ch</title></head><body><p id="cmsg">Please enable JS and disable any ad blocker</p>'
           "<script>var dd={'rt':'c'}</script></body></html>")


def main():
    os.makedirs(HERE, exist_ok=True)
    files = {
        "category_page1.html": category(1, 2, [tile(0, "Examplewerk", 7.50, saving=10.00, unit_price=1.50, online=True),
                                                tile(1, "Sampleco", 4.20, unit_price=0.42, unit="1ST", rating=4.0, reviews=3)]),
        "category_page2.html": category(2, 2, [tile(2, "Examplewerk", 12.00, unit_price=2.40, rating=None, reviews=0),
                                                tile(1, "Sampleco", 4.20, unit_price=0.42, unit="1ST", rating=4.0, reviews=3)]),
        "product_page.html": product(),
        "blocked_page.html": BLOCKED,
    }
    for name, text in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as handle:
            handle.write(text)


if __name__ == "__main__":
    main()
