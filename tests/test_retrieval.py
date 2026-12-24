import httpx
import pytest

from sitechat.crawler import crawl
from sitechat.extract import chunk_text, extract_page
from sitechat.store import Index
from sitechat.text import normalize, query_terms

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
