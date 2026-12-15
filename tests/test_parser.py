import os

import pytest

from coop_scraper import CoopScraper, PageError, category_url, parse_category, parse_product, product_id, product_url
from coop_scraper.client import ScrapeError

FIX = os.path.join(os.path.dirname(__file__), "fixtures")
CAT = "https://www.coop.ch/de/lebensmittel/example/c/m_0000"


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return handle.read()


def test_category_url_paging_and_robots():
    assert category_url(CAT) == CAT + "?page=1&pageSize=60"
    assert category_url(CAT + "?page=5&sort=price&text=x", 3) == CAT + "?page=3&pageSize=60"
    assert category_url("/de/lebensmittel/example/c/m_0000", 2) == CAT + "?page=2&pageSize=60"
    with pytest.raises(ValueError):
        category_url("https://www.coop.ch/de/search/?text=kaffee")
    with pytest.raises(ValueError):
        category_url("https://www.example.com/de/x/c/m_1")


def test_product_url():
    url = "https://www.coop.ch/de/lebensmittel/example/p/900000?context=x"
    assert product_url(url) == "https://www.coop.ch/de/lebensmittel/example/p/900000"
    assert product_id(url) == "900000" and product_id("900000") == "900000"
    with pytest.raises(ValueError):
        product_url("900000")
    with pytest.raises(ValueError):
        product_url(CAT)


def test_parse_category():
    page = parse_category(load("category_page1.html"))
    assert page["category"] == "Example Coffee" and page["page"] == 1 and page["last_page"] == 2
    assert len(page["products"]) == 2  # the banner tile is skipped
    first = page["products"][0]
    assert first["product_id"] == "900000" and first["brand"] == "Examplewerk"
    assert (first["price"], first["old_price"], first["on_sale"], first["percent_off"]) == (7.5, 10.0, True, 25)
    assert (first["unit_price"], first["unit"], first["quantity"]) == (1.5, "100g", "500g")
    assert first["online_only"] is True and first["category_path"] == "lebensmittel > example > example-coffee"
    assert first["url"] == "https://www.coop.ch/de/lebensmittel/example/example-coffee/examplewerk-coffee-0/p/900000"
    assert first["image_url"] == "https://www.coop.ch/img/produkte/310_310/RGB/900000_001.jpg"
    second = page["products"][1]
    assert second["on_sale"] is False and second["old_price"] is None and second["unit"] == "1ST"


def test_parse_product():
    d = parse_product(load("product_page.html"))
    assert d["name"] == "Examplewerk Example Coffee 0" and d["brand"] == "Examplewerk" and d["gtin"] == "0000000000000"
    assert (d["price"], d["currency"], d["availability"]) == (9.9, "CHF", "InStock")
    assert (d["rating"], d["review_count"]) == (4.5, 12)
    assert d["country"] == "Example Land" and d["article_number"] == "900000"
    assert d["description"] == "Example roast.\n500g." and d["usage"] == "A fictional coffee for tests."
    assert d["url"] == "https://www.coop.ch/lebensmittel/example/p/900000"


def test_blocked_page_raises():
    with pytest.raises(PageError):
        parse_category(load("blocked_page.html"))
    with pytest.raises(PageError):
        parse_product(load("blocked_page.html"))


class FakeScraper(CoopScraper):
    def __init__(self, pages):
        super().__init__(token="test", delay=0)
        self.pages = pages
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        self.requests += 1
        name = self.pages.get("page=2" if "page=2&" in url else "first")
        if not name:
            raise ScrapeError("not found", 404)
        return load(name)


def test_iter_category_pages_and_dedupes():
    s = FakeScraper({"first": "category_page1.html", "page=2": "category_page2.html"})
    rows = s.category(CAT)
    assert [r["product_id"] for r in rows] == ["900000", "900001", "900002"]
    assert s.calls == [CAT + "?page=1&pageSize=60", CAT + "?page=2&pageSize=60"]


def test_max_products_stops_early():
    s = FakeScraper({"first": "category_page1.html", "page=2": "category_page2.html"})
    assert len(s.category(CAT, max_products=1)) == 1 and len(s.calls) == 1


def test_product_retries_once_on_block():
    s = FakeScraper({"first": "blocked_page.html"})
    with pytest.raises(PageError):
        s.product("https://www.coop.ch/de/lebensmittel/example/p/900000")
    assert len(s.calls) == 2


def test_default_delay_follows_robots(monkeypatch):
    monkeypatch.setenv("SCRAPEDO_TOKEN", "x")
    assert CoopScraper().delay == 5.0
    monkeypatch.delenv("SCRAPEDO_TOKEN")
    with pytest.raises(ValueError):
        CoopScraper()
