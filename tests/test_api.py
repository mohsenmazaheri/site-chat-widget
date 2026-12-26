import asyncio
import json
from dataclasses import replace
from pathlib import Path

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from sitechat.app import create_app
from sitechat.config import Settings
from sitechat.crawler import load_directory
from sitechat.llm import ClaudeAnswerer
from sitechat.store import Index

DEMO = Path(__file__).parent.parent / "demo_site"


@pytest.fixture
def settings(tmp_path):
    db = tmp_path / "i.db"
    Index(db).replace_all(load_directory(DEMO, "http://testserver/demo"))
    return Settings(db_path=str(db), mode="demo", rate_limit_per_minute=5,
                    allowed_origins=("https://shop.test",))


def ask(client, message, session_id=None):
    response = client.post("/api/chat", json={"message": message, "session_id": session_id})
    assert response.status_code == 200, response.text
    return [json.loads(p[6:]) for p in response.text.split("\n\n") if p]


@pytest.mark.parametrize(
    ("question", "page"),
    [
        ("هزینه ارسال چقدر است؟", "shipping"),
        ("شرایط مرجوعی چیست؟", "returns"),
        ("کفش ضدآب دارید؟", "alborz-boot"),
        ("چادر چهارنفره موجوده؟", "dena-tent"),
        ("کیسه خواب برای هوای سرد", "kavir-bag"),
        ("گارانتی کوله چند ماهه؟", "warranty"),
    ],
)
def test_demo_retrieval(settings, question, page):
    hits = Index(settings.db_path).search(question)
    assert page in " ".join(h.url for h in hits[:3])


def test_demo_chat_streams_answer_and_sources(settings):
    events = ask(TestClient(create_app(settings)), "هزینه ارسال چقدر است؟")
    assert [events[0]["type"], events[-1]["type"]] == ["session", "done"]
    assert "۹۵ هزار تومان" in "".join(e.get("text", "") for e in events)
    assert any("shipping" in s["url"] for e in events if e["type"] == "sources" for s in e["items"])


def test_client_cannot_choose_its_session_id(settings):
    events = ask(TestClient(create_app(settings)), "سلام ارسال", "guessed")
    assert events[0]["session_id"] != "guessed"


def test_limits_and_cors(settings):
    client = TestClient(create_app(settings))
    assert client.post("/api/chat", json={"message": "x" * 1001}).status_code == 422
    assert client.post("/api/chat", json={"message": "   "}).status_code == 422
    ok = client.post("/api/chat", json={"message": "hi"}, headers={"Origin": "https://shop.test"})
    bad = client.post("/api/chat", json={"message": "hi"}, headers={"Origin": "https://evil.test"})
    assert ok.headers["access-control-allow-origin"] == "https://shop.test"
    assert "access-control-allow-origin" not in bad.headers
    codes = [client.post("/api/chat", json={"message": "hi"}).status_code for _ in range(5)]
    assert codes[-1] == 429


def fake_claude(captured, stop_reason="end_turn", status=200):
    """The real SDK over a fake transport, so request building and SSE parsing are both tested."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        captured.append(body)
        if status != 200:
            return httpx2.Response(status, json={"type": "error", "error": {"type": "x", "message": "m"}})
        source = next((b["source"] for b in body["messages"][-1]["content"]
                       if b["type"] == "search_result"), "")
        events = [
            {"type": "message_start", "message": {
                "id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
                "content": [], "stop_reason": None, "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1}}},
            {"type": "content_block_start", "index": 0,
             "content_block": {"type": "text", "text": "", "citations": []}},
            {"type": "content_block_delta", "index": 0,
             "delta": {"type": "text_delta", "text": "۹۵ هزار تومان"}},
            {"type": "content_block_delta", "index": 0, "delta": {
                "type": "citations_delta", "citation": {
                    "type": "search_result_location", "source": source, "title": "t",
                    "cited_text": "c", "search_result_index": 0,
                    "start_block_index": 0, "end_block_index": 1}}},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": stop_reason, "stop_sequence": None},
             "usage": {"output_tokens": 5}},
            {"type": "message_stop"},
        ]
        text = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, text=text)

    client = anthropic.AsyncAnthropic(
        api_key="test", max_retries=0,
        http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    return ClaudeAnswerer("Test", "claude-opus-5-6", client)


def test_llm_answer_cites_only_used_sources_and_keeps_history(settings):
    captured = []
    client = TestClient(create_app(settings, answerer=fake_claude(captured)))
    events = ask(client, "هزینه ارسال چقدر است؟")
    sources = next(e["items"] for e in events if e["type"] == "sources")
    assert len(sources) == 1 and "shipping" in sources[0]["url"]

    ask(client, "و برای شهرستان؟", events[0]["session_id"])
    messages = captured[1]["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert messages[0]["content"] == "هزینه ارسال چقدر است؟"  # old search results are not resent
    assert any("shipping" in b.get("source", "") for b in messages[2]["content"])


@pytest.mark.parametrize("kwargs", [{"stop_reason": "refusal"}, {"status": 401}, {"status": 529}])
def test_llm_failures_become_error_events_and_are_not_remembered(settings, kwargs):
    captured = []
    answerer = fake_claude(captured, **kwargs)
    events = ask(TestClient(create_app(settings, answerer=answerer)), "ارسال")
    assert "error" in [e["type"] for e in events]
    assert "sources" not in [e["type"] for e in events]


def test_other_models_do_not_send_fallbacks():
    answerer = fake_claude([])
    answerer.model = "claude-haiku-5-5"
    assert "fallbacks" not in answerer.build_request("q", [], [])


def test_unexpected_crash_is_reported_in_stream(settings):
    class Broken:
        async def stream(self, *_):
            await asyncio.sleep(0)
            raise RuntimeError("boom")
            yield

    events = ask(TestClient(create_app(settings, answerer=Broken())), "ارسال")
    assert [e["type"] for e in events] == ["session", "error", "done"]


@pytest.mark.parametrize(
    ("question", "page"),
    [
        ("How much is shipping?", "shipping"),
        ("What is your return policy?", "returns"),
        ("Do you have waterproof boots?", "alborz-boot"),
        ("Is the four-person tent in stock?", "dena-tent"),
    ],
)
def test_english_demo_shop_finds_the_right_page(tmp_path, question, page):
    index = Index(tmp_path / "en.db")
    index.replace_all(load_directory(DEMO.parent / "demo_site_en", "http://testserver/demo"))
    assert index.search(question)[0].url.endswith(f"/{page}.html")


def test_daily_limit_covers_all_visitors(settings):
    client = TestClient(create_app(replace(settings, daily_limit=2)))
    ask(client, "ارسال")
    ask(client, "ارسال")
    assert client.post("/api/chat", json={"message": "ارسال"}).status_code == 503
