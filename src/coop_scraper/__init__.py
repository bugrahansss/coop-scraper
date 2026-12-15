"""Scrape coop.ch category listings (prices, unit prices, promotions, ratings) and product pages (GTIN, availability, country) with Python."""

from .client import CoopScraper, ScrapeError
from .parser import (
    DETAIL_FIELDS,
    PRODUCT_FIELDS,
    PageError,
    category_url,
    parse_category,
    parse_product,
    product_id,
    product_information,
    product_url,
)

__version__ = "0.1.0"

__all__ = [
    "CoopScraper",
    "ScrapeError",
    "PageError",
    "DETAIL_FIELDS",
    "PRODUCT_FIELDS",
    "category_url",
    "parse_category",
    "parse_product",
    "product_id",
    "product_information",
    "product_url",
]
