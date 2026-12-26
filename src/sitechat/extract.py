"""Turn an HTML page into clean text plus structured product data (schema.org JSON-LD)."""

import json
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin

from bs4 import BeautifulSoup

NOISE_TAGS = ["script", "style", "noscript", "template", "svg", "nav", "footer", "header", "form"]
BLOCK_TAGS = ["h1", "h2", "h3", "h4", "p", "li", "tr", "dt", "dd", "blockquote", "figcaption"]


@dataclass
class Page:
    url: str
    title: str
    text: str
    product: dict | None = None
    links: list[str] = field(default_factory=list)
    canonical: str = ""


def _json_ld_nodes(soup: BeautifulSoup):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            stack = [json.loads(tag.string or "")]
        except json.JSONDecodeError:
            continue  # broken markup is common in the wild; ignore it
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                yield node
                if "@graph" in node:
                    stack.append(node["@graph"])


def _first(value):
    return value[0] if isinstance(value, list) and value else value


def _extract_product(soup: BeautifulSoup, url: str) -> dict | None:
    for node in _json_ld_nodes(soup):
        types = node.get("@type")
        if "Product" not in (types if isinstance(types, list) else [types]):
            continue
        offer = _first(node.get("offers")) or {}
        if not isinstance(offer, dict):
            offer = {}
        brand = node.get("brand")
        image = _first(node.get("image"))
        if isinstance(image, dict):
            image = image.get("url")
        # WooCommerce puts price and currency one level deeper, in priceSpecification.
        spec = _first(offer.get("priceSpecification"))
        if isinstance(spec, dict):
            offer = {**spec, **offer}
        price = offer.get("price", offer.get("lowPrice"))
        return {
            "name": str(node.get("name") or ""),
            "sku": str(node.get("sku") or ""),
            "brand": str((brand.get("name") if isinstance(brand, dict) else brand) or ""),
            "price": "" if price is None else str(price),
            "currency": str(offer.get("priceCurrency") or ""),
            # "https://schema.org/InStock" -> "InStock"
            "availability": str(offer.get("availability") or "").rsplit("/", 1)[-1],
            "image": urljoin(url, image) if isinstance(image, str) and image else "",
        }
    return None


def extract_page(html: str, url: str) -> Page:
    soup = BeautifulSoup(html, "html.parser")
    product = _extract_product(soup, url)
    links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=True)]
    canonical = soup.find("link", rel="canonical", href=True)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    for tag in soup(NOISE_TAGS):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    lines = []
    for block in root.find_all(BLOCK_TAGS):
        if block.find(BLOCK_TAGS):
            continue  # only leaves, so nested blocks are not repeated
        line = re.sub(r"\s+", " ", block.get_text(" ", strip=True))
        if line and (not lines or lines[-1] != line):
            lines.append(line)
    text = "\n".join(lines) or re.sub(r"\s+", " ", root.get_text(" ", strip=True))
    return Page(
        url=url, title=title or url, text=text, product=product, links=links,
        canonical=urljoin(url, canonical["href"]) if canonical else "",
    )


def chunk_text(text: str, max_chars: int = 900) -> list[str]:
    """Pack whole lines into chunks; the last line repeats at the start of the next chunk."""
    lines: list[str] = []
    for line in text.splitlines():
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            lines.append(line[:cut])
            line = line[cut:].strip()
        if line:
            lines.append(line)

    chunks: list[str] = []
    current: list[str] = []
    for line in lines:
        if current and sum(map(len, current)) + len(line) > max_chars:
            chunks.append("\n".join(current))
            overlap = current[-1]
            current = [overlap] if len(overlap) + len(line) <= max_chars else []
        current.append(line)
    if current:
        chunks.append("\n".join(current))
    return chunks
