"""Polite same-site crawler: robots.txt, sitemap.xml, then breadth-first links."""

import logging
import re
import time
from collections import deque
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote, urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from .extract import Page, extract_page

log = logging.getLogger(__name__)

USER_AGENT = "site-chat-widget/0.1"
MAX_BYTES = 3_000_000
SKIP_PATH = re.compile(
    r"\.(jpe?g|png|gif|webp|svg|pdf|zip|mp4|css|js|xml|ico|woff2?)$"
    r"|/(cart|checkout|my-account|wp-admin|wp-login)",
    re.IGNORECASE,
)
# Shop links that change the cart when opened, or show the same products in another order.
SKIP_QUERY = re.compile(
    r"(^|&)(add-to-cart|remove_item|add_to_wishlist|orderby|filter_\w+|min_price|max_price"
    r"|replytocom|_wpnonce)=",
    re.IGNORECASE,
)


def _origin(url: str) -> tuple[str, str]:
    parts = urlsplit(url)
    return parts.scheme, parts.netloc.lower()


def _get(client: httpx.Client, url: str) -> tuple[str, httpx.Headers, bytes] | None:
    """Fetch with a size cap. Returns (final_url, headers, body), or None on any failure."""
    try:
        with client.stream("GET", url) as response:
            if response.status_code != 200:
                return None
            body = bytearray()
            for part in response.iter_bytes():
                body += part
                if len(body) > MAX_BYTES:
                    log.warning("skipping %s: larger than %d bytes", url, MAX_BYTES)
                    return None
            return str(response.url), response.headers, bytes(body)
    except httpx.HTTPError as exc:
        log.warning("skipping %s: %s", url, exc)
        return None


def _sitemap_urls(
    client: httpx.Client, start_url: str, limit: int, declared: list[str]
) -> list[str]:
    # robots.txt names the real one; WordPress, for example, uses /wp-sitemap.xml.
    pending, seen, found = deque(declared or [urljoin(start_url, "/sitemap.xml")]), set(), []
    while pending and len(found) < limit and len(seen) < 20:
        sitemap = pending.popleft()
        if sitemap in seen or _origin(sitemap) != _origin(start_url):
            continue
        seen.add(sitemap)
        if (result := _get(client, sitemap)) is None:
            continue
        # A regex is enough for <loc> and avoids XML entity-expansion attacks.
        for loc in re.findall(rb"<loc>\s*([^<\s]+)\s*</loc>", result[2]):
            url = loc.decode("utf-8", "replace").replace("&amp;", "&")
            (pending if urlsplit(url).path.endswith(".xml") else found).append(url)
    return found


def crawl(
    start_url: str,
    max_pages: int = 200,
    delay: float = 0.3,
    client: httpx.Client | None = None,
) -> Iterator[Page]:
    own_client = client is None
    client = client or httpx.Client(
        headers={"User-Agent": USER_AGENT}, timeout=15, follow_redirects=True
    )
    try:
        robots = RobotFileParser()
        robots_file = _get(client, urljoin(start_url, "/robots.txt"))
        robots.parse(robots_file[2].decode("utf-8", "replace").splitlines() if robots_file else [])

        queue = deque([start_url, *_sitemap_urls(client, start_url, max_pages, robots.site_maps() or [])])
        seen: set[str] = set()
        indexed: set[str] = set()
        duplicates: dict[str, Page] = {}  # canonical address -> a page that names it
        while queue and len(indexed) < max_pages:
            url = urldefrag(queue.popleft()).url
            if url in seen or _origin(url) != _origin(start_url):
                continue
            seen.add(url)
            parts = urlsplit(url)
            if SKIP_PATH.search(parts.path) or SKIP_QUERY.search(parts.query):
                continue
            if not robots.can_fetch(USER_AGENT, url):
                continue
            result = _get(client, url)
            time.sleep(delay)
            if result is None:
                continue
            final_url, headers, body = result
            if final_url != url:
                if final_url in seen or _origin(final_url) != _origin(start_url):
                    continue  # redirected off-site, or to a page we already have
                seen.add(final_url)
            if "html" not in headers.get("content-type", ""):
                continue
            charset = re.search(r"charset=([\w-]+)", headers.get("content-type", ""))
            try:
                html = body.decode(charset[1] if charset else "utf-8", "replace")
            except LookupError:
                html = body.decode("utf-8", "replace")
            page = extract_page(html, final_url)
            queue.extend(page.links)
            original = page.canonical
            if original and original != final_url and _origin(original) == _origin(start_url):
                queue.append(original)
                duplicates.setdefault(urldefrag(original).url, page)
                continue
            if page.text or page.product:
                indexed.add(final_url)
                yield page
        # A canonical address can be wrong. Content is worth more than a tidy URL, so keep the copy.
        for original, page in duplicates.items():
            if original not in indexed and page.text and len(indexed) < max_pages:
                log.warning("canonical %s was not found, keeping %s", original, page.url)
                indexed.add(page.url)
                yield page
    finally:
        if own_client:
            client.close()


def load_directory(directory: Path, base_url: str) -> Iterator[Page]:
    """Index a folder of .html files (static export) without running a server."""
    for path in sorted(directory.rglob("*.html")):
        url = base_url.rstrip("/") + "/" + quote(path.relative_to(directory).as_posix())
        yield extract_page(path.read_text(encoding="utf-8"), url)
