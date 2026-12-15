"""Parse coop.ch category and product pages.

Category pages carry their product tiles as JSON in an HTML attribute,
``data-pagecontent-json='...'`` (HTML-escaped). Inside, the anchor named
``productTile`` holds ``elements``: one dict per product with title, brand,
price, unit price, old price, saving, rating and category path. Pages are
walked with ``?page=N&pageSize=60``.

Product pages carry a schema.org ``Product`` block (JSON-LD) with GTIN,
price, availability and rating, plus a "Produktinformation" table with the
country of production, description, usage notes and article number.
"""

from __future__ import annotations

import html as htmllib
import json
import re
from typing import Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

BASE = "https://www.coop.ch"
PAGE_SIZE = 60

# Query keys robots.txt disallows (?sort=, ?text=, posFilter) are dropped.
DROP_KEYS = {"page", "pageSize", "sort", "text"}
BLOCKED = ("/search", "/catalog", "/register", "/my-account", "/cart", "/checkout", "/wishlist", "/ajax")

PRODUCT_FIELDS = [
    "product_id", "name", "brand", "price", "old_price", "on_sale", "percent_off", "quantity",
    "unit_price", "unit", "rating", "review_count", "online_only", "category_path", "url", "image_url",
]
DETAIL_FIELDS = [
    "product_id", "name", "brand", "gtin", "price", "currency", "availability", "rating", "review_count",
    "country", "description", "usage", "article_number", "url", "image_url",
]


class PageError(ValueError):
    """The HTML has no product data (a block page or an unexpected layout)."""


def _parts(url: str):
    if not url.startswith("http"):
        url = BASE + "/" + url.lstrip("/")
    parts = urlsplit(url)
    if parts.netloc not in ("www.coop.ch", "coop.ch"):
        raise ValueError(f"Not a coop.ch URL: {url}")
    return parts


def category_url(url: str, page: int = 1, page_size: int = PAGE_SIZE) -> str:
    """Absolute category URL (``/c/<code>``) for ``page`` (1-based)."""
    parts = _parts(url)
    path = parts.path.rstrip("/")
    if "/c/" not in path:
        raise ValueError(f"Not a category URL (/c/<code>): {url}")
    if any(b in path for b in BLOCKED):
        raise ValueError(f"robots.txt disallows this path: {url}")
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k not in DROP_KEYS and "posFilter" not in v]
    query += [("page", str(page)), ("pageSize", str(page_size))]
    return urlunsplit(("https", "www.coop.ch", path, urlencode(query), ""))


def product_id(url_or_id: str) -> str:
    ref = str(url_or_id).strip()
    if ref.isdigit():
        return ref
    m = re.search(r"/p/(\d+)", _parts(ref).path)
    if not m:
        raise ValueError(f"Not a product URL (/p/<id>): {url_or_id}")
    return m.group(1)


def product_url(url: str) -> str:
    """Canonical product URL. coop.ch has no short /p/<id> address, so the full URL is needed."""
    ref = str(url).strip()
    if ref.isdigit():
        raise ValueError(f"Pass the full product URL (…/p/{ref}); coop.ch has no short address for an ID")
    parts = _parts(ref)
    product_id(ref)
    return urlunsplit(("https", "www.coop.ch", parts.path, "", ""))


def _num(value) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace("'", "").replace("’", ""))
    except ValueError:
        return None


def _abs(href: Optional[str]) -> Optional[str]:
    if not href:
        return None
    if href.startswith("//"):
        return "https:" + href
    return href if href.startswith("http") else BASE + href


def page_content(html: str) -> Dict:
    m = re.search(r"data-pagecontent-json='([^']*)'", html) or re.search(r'data-pagecontent-json="([^"]*)"', html)
    if not m:
        raise PageError("No data-pagecontent-json on the page (blocked or not a coop.ch list page)")
    return json.loads(htmllib.unescape(m.group(1)))


def parse_tile(e: Dict) -> Dict:
    price = _num(e.get("price"))
    old = _num(e.get("saving"))
    on_sale = bool(old and price is not None and old > price)
    notice = json.dumps(e.get("notice") or {}, ensure_ascii=False)
    image = (e.get("image") or {})
    srcset = image.get("srcset") or []
    return {
        "product_id": str(e.get("id")) if e.get("id") is not None else None,
        "name": (e.get("title") or "").strip() or None,
        "brand": e.get("brand"),
        "price": price,
        "old_price": old if on_sale else None,
        "on_sale": on_sale,
        "percent_off": round((1 - price / old) * 100) if on_sale and old else 0,
        "quantity": e.get("quantity"),
        "unit_price": _num(e.get("priceContextPrice")),
        "unit": e.get("priceContextAmount"),
        "rating": _num(e.get("ratingValue")) if int(e.get("ratingAmount") or 0) else None,  # 0.0 means unrated
        "review_count": int(e.get("ratingAmount") or 0),
        "online_only": "nur online" in notice,
        "category_path": " > ".join(e.get("udoCat") or []),
        "url": _abs(e.get("href")),
        "image_url": _abs(srcset[-1][0] if srcset else image.get("src")),
    }


def parse_category(html: str) -> Dict:
    """One category page: products, current page and last page."""
    content = page_content(html)
    tiles: List[Dict] = []
    for anchor in content.get("anchors") or []:
        if anchor.get("name") == "productTile":
            tiles += (anchor.get("json") or {}).get("elements") or []
    products = [parse_tile(e) for e in tiles if ".producttile.Product" in (e.get("elementType") or "") and e.get("id")]
    current = re.search(r'pagination__current">\s*(\d+)', html)
    pages = [int(n) for n in re.findall(r'title="Seite (\d+)"', html)]
    page = int(current.group(1)) if current else 1
    title = re.search(r"<title>\s*([^<|]+)", html)
    return {
        "category": title.group(1).replace("online kaufen", "").strip() if title else None,
        "page": page,
        "last_page": max(pages + [page]),
        "products": products,
    }


def _ld_product(html: str) -> Dict:
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict) and item.get("@type") == "Product":
                return item
    return {}


def _text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    fragment = htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment))
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in fragment.split("\n")]
    return "\n".join(line for line in lines if line)


def product_information(html: str) -> Dict[str, str]:
    """The rows of the "Produktinformation" table, title -> text."""
    rows = {}
    for title, body in re.findall(
            r'<h3 class="productInformation__title[^"]*">(.*?)</h3>\s*<div class="productInformation__content[^"]*"[^>]*>(.*?)</div>\s*(?=</div>|<a)',
            html, re.S):
        key = _text(title)
        if key and key not in rows:
            rows[key] = _text(body)
    return rows


def parse_product(html: str) -> Dict:
    ld = _ld_product(html)
    if not ld.get("name"):
        raise PageError("No schema.org Product on the page (blocked or not a product page)")
    offer = ld.get("offers") or {}
    if isinstance(offer, list):
        offer = offer[0] if offer else {}
    rating = ld.get("aggregateRating") or {}
    info = product_information(html)
    images = ld.get("image") or []
    return {
        "product_id": str(ld.get("productID") or ""),
        "name": ld.get("name"),
        "brand": (ld.get("brand") or {}).get("name") if isinstance(ld.get("brand"), dict) else ld.get("brand"),
        "gtin": ld.get("gtin13") or ld.get("gtin8") or ld.get("gtin"),
        "price": _num(offer.get("price")),
        "currency": offer.get("priceCurrency"),
        "availability": (offer.get("availability") or "").rsplit("/", 1)[-1] or None,
        "rating": _num(rating.get("ratingValue")),
        "review_count": int(rating.get("reviewCount") or 0),
        "country": info.get("Produktionsland") or info.get("Herkunft"),
        "description": info.get("Beschreibung") or _text(ld.get("description") or ""),
        "usage": info.get("Verwendungshinweise"),
        "article_number": info.get("Artikelnummer"),
        "url": (ld.get("url") or offer.get("url") or "").replace(":443", "") or None,
        "image_url": _abs(images[0] if isinstance(images, list) and images else images or None),
        "information": info,
    }
