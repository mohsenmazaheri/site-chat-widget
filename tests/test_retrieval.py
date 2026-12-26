from pathlib import Path

import httpx
import pytest

from sitechat.crawler import crawl, load_directory
from sitechat.evaluate import evaluate
from sitechat.extract import chunk_text, extract_page
from sitechat.store import Index
from sitechat.text import normalize, query_terms, stem

PRODUCT = """<html><head><title>Boot</title><script type="application/ld+json">
{"@graph":[{"@type":["Product"],"name":"Boot","image":["/b.jpg"],
"offers":[{"price":"49.5","priceCurrency":"EUR","availability":"https://schema.org/InStock"}]}]}
</script></head><body><nav><p>menu junk</p></nav><main><ul><li>Waterproof</li></ul></main></body></html>"""


def test_normalize_unifies_persian_variants():
    assert normalize("كفش‌هاي ۱۲") == "کفش های 12"
    assert query_terms("آیا کفش‌های ضدآب دارید؟") == ["کفش", "ضداب"]


def test_extracts_product_and_drops_navigation():
    page = extract_page(PRODUCT, "https://shop.test/boot")
    assert page.product["price"] == "49.5"
    assert page.product["availability"] == "InStock"
    assert page.product["image"] == "https://shop.test/b.jpg"
    assert page.text == "Waterproof"


def test_broken_json_ld_is_ignored():
    page = extract_page('<script type="application/ld+json">{oops</script><p>hi</p>', "https://a.test")
    assert page.product is None and page.text == "hi"


@pytest.mark.parametrize("text", ["word " * 1000, "x" * 5000, "line\n" * 900])
def test_chunks_respect_limit(text):
    chunks = chunk_text(text, 300)
    assert len(chunks) > 1
    assert all(len(c.replace("\n", "")) <= 300 for c in chunks)


def test_search_is_safe_and_ranked(tmp_path):
    index = Index(tmp_path / "i.db")
    index.replace_all([
        extract_page(PRODUCT, "https://shop.test/boot"),
        extract_page("<title>ارسال</title><p>هزینه ارسال ۹۵ هزار تومان است</p>", "https://shop.test/s"),
    ])
    assert index.search("هزينه ارسال")[0].url == "https://shop.test/s"  # Arabic yeh
    assert "49.5" in index.search("waterproof boot")[0].body
    assert index.search('" OR * NEAR( title:') == []
    assert index.search("؟!") == []


def test_empty_crawl_keeps_old_index(tmp_path):
    index = Index(tmp_path / "i.db")
    index.replace_all([extract_page("<p>hello</p>", "https://a.test")])
    with pytest.raises(ValueError):
        index.replace_all([])
    assert index.count() == 1


def test_crawler_obeys_robots_and_stays_on_site():
    requested = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        html = {"content-type": "text/html; charset=utf-8"}
        match request.url.path:
            case "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nDisallow: /private")
            case "/sitemap.xml":
                return httpx.Response(200, text="<loc>https://shop.test/from-sitemap</loc>")
            case "/":
                links = ["/a#x", "/a", "/private", "/pic.jpg", "https://evil.test/", "/away"]
                body = "".join(f'<a href="{u}">l</a>' for u in links)
                return httpx.Response(200, headers=html, text=f"<p>home</p>{body}")
            case "/away":
                return httpx.Response(302, headers={"location": "https://evil.test/"})
            case _:
                return httpx.Response(200, headers=html, text=f"<p>{request.url}</p>")

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    urls = [p.url for p in crawl("https://shop.test/", delay=0, client=client)]
    assert urls == ["https://shop.test/", "https://shop.test/from-sitemap", "https://shop.test/a"]
    assert "https://shop.test/private" not in requested


@pytest.mark.parametrize(
    ("word", "base"),
    [("tents", "tent"), ("boxes", "box"), ("batteries", "battery"), ("glass", "glass"),
     ("bus", "bus"), ("کفشهای", "کفش"), ("چادرهاتون", "چادر"), ("ارسالتون", "ارسال"), ("بها", "بها")],
)
def test_stem(word, base):
    assert stem(word) == base


def test_woocommerce_price_is_read():
    page = extract_page(
        """<script type="application/ld+json">{"@type":"Product","name":"Boot","offers":[{
        "@type":"Offer","availability":"http://schema.org/InStock","priceSpecification":[
        {"price":"49.00","priceCurrency":"EUR"}]}]}</script><p>x</p>""", "https://shop.test/b")
    assert (page.product["price"], page.product["currency"]) == ("49.00", "EUR")


def test_crawler_uses_declared_sitemap_and_never_touches_the_cart():
    requested = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.raw_path.decode())
        match request.url.path:
            case "/robots.txt":
                return httpx.Response(200, text="Sitemap: https://shop.test/wp-sitemap.xml")
            case "/wp-sitemap.xml":
                return httpx.Response(200, text="<loc>https://shop.test/hidden</loc>")
            case "/" | "/hidden":
                body = f"""<link rel="canonical" href="{request.url.path}"><p>text</p>
                <a href="/?add-to-cart=5">b</a><a href="/?orderby=price">s</a>
                <a href="/?utm_source=x">u</a>"""
                return httpx.Response(200, headers={"content-type": "text/html"}, text=body)
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    pages = list(crawl("https://shop.test/", delay=0, client=client))
    assert [p.url for p in pages] == ["https://shop.test/", "https://shop.test/hidden"]
    assert not any("add-to-cart" in path or "orderby" in path for path in requested)


def test_page_with_a_broken_canonical_is_kept():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path != "/":
            return httpx.Response(404)
        body = '<link rel="canonical" href="/gone"><p>Shipping is free.</p>'
        return httpx.Response(200, headers={"content-type": "text/html"}, text=body)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert [p.url for p in crawl("https://shop.test/", delay=0, client=client)] == ["https://shop.test/"]


def test_partial_crawl_does_not_replace_a_good_index(tmp_path):
    index = Index(tmp_path / "i.db")
    pages = [extract_page("<p>hello</p>", f"https://a.test/{n}") for n in range(5)]
    index.replace_all(pages)
    with pytest.raises(ValueError, match="only 2 pages"):
        index.replace_all(pages[:2], allow_shrink=False)
    assert index.page_count() == 5


@pytest.mark.parametrize(("site", "questions"), [("demo_site", "demo_fa"), ("demo_site_en", "demo_en")])
def test_retrieval_quality_does_not_drop(tmp_path, site, questions):
    root = Path(__file__).parent.parent
    index = Index(tmp_path / "i.db")
    index.replace_all(load_directory(root / site, "https://shop.test"))
    scores = evaluate(index, root / "evals" / f"{questions}.jsonl")
    assert scores.top3 / scores.answerable >= 0.95
    assert scores.correctly_empty == scores.unanswerable
