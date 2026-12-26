import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from server import Assistant, create_app
from shop import Shop

SHOP = Shop(Path(__file__).parent / "catalog.json")


def fake_model(*rounds):
    """An Ollama that plays the given rounds and records what it was sent."""
    sent, script = [], iter(rounds)

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, text="\n".join(json.dumps({"message": m}) for m in next(script)))

    client = TestClient(create_app(Assistant(SHOP, "http://ollama", "m", httpx.MockTransport(handler))))
    return client, sent


def call(name, **arguments):
    return {"content": "", "tool_calls": [{"function": {"name": name, "arguments": arguments}}]}


def ask(client, message, session_id=None):
    response = client.post("/api/chat", json={"message": message, "session_id": session_id})
    assert response.status_code == 200
    return [json.loads(p[6:]) for p in response.text.split("\n\n") if p]


def ids(products):
    return [p["id"] for p in products]


def test_search_finds_phones_but_not_headphones():
    assert set(ids(SHOP.search("phones"))) == {"phone-x1", "phone-x1-pro", "phone-a5"}


def test_search_respects_the_price_limit():
    assert ids(SHOP.search("phone", 200)) == ["phone-a5"]


@pytest.mark.parametrize("args", [None, "x", {}, {"query": 5, "max_price": "cheap"}, {"query": []}])
def test_bad_model_arguments_never_raise(args):
    assert isinstance(SHOP.call("search_products", args)[0], str)


def test_price_limit_written_as_text_is_understood():
    assert ids(SHOP.call("search_products", {"query": "phone", "max_price": "€200"})[1]) == ["phone-a5"]


def test_unknown_tool_and_topic_are_answered():
    assert "Unknown tool" in SHOP.call("drop_table", {})[0]
    assert "Unknown topic" in SHOP.call("shop_info", {"topic": "x"})[0]


def test_answer_uses_tool_result_and_shows_only_named_products():
    client, sent = fake_model(
        [call("search_products", query="phone")],
        [{"content": "We have the Orvia A5 "}, {"content": "Smartphone for €159.00."}],
    )
    events = ask(client, "Cheap phone?")
    assert "Orvia A5 Smartphone, 64 GB | €159.00" in sent[1]["messages"][-1]["content"]
    done = events[-1]
    assert ids(done["products"]) == ["phone-a5"]
    assert done["products"][0]["price"] == "€159.00"
    assert done["human"] is False


def test_products_named_in_the_question_are_looked_up_without_the_model():
    client, sent = fake_model([{"content": "The Ranna Laptop Backpack fits up to 15.6 inches."}])
    done = ask(client, "Will a 16 inch laptop fit in your backpack?")[-1]
    result = sent[0]["messages"][-1]
    assert result["role"] == "tool"
    assert "Fits laptops up to: 15.6 in" in result["content"]
    assert ids(done["products"]) == ["backpack"]


def test_questions_about_the_shop_itself_trigger_no_product_search():
    for question in ("How long does delivery take?", "Can I return something?", "Hi"):
        assert SHOP.mentioned(question) == []


def test_price_on_the_card_comes_from_the_catalogue_not_the_model():
    client, _ = fake_model(
        [call("search_products", query="kettle")],
        [{"content": "The Casana Stainless-Steel Electric Kettle costs €1.00."}],
    )
    assert ask(client, "Kettle?")[-1]["products"][0]["price"] == "€39.00"


def test_words_before_a_tool_call_are_cleared():
    client, _ = fake_model(
        [{"content": "Let me look."}, call("shop_info", topic="returns")],
        [{"content": "14 days."}],
    )
    assert [e["type"] for e in ask(client, "Returns?")] == ["session", "text", "clear", "text", "done"]


def test_a_model_that_only_calls_tools_is_stopped():
    client, sent = fake_model(*[[call("offer_human")]] * 4)
    events = ask(client, "?")
    assert len(sent) == 4
    assert "tools" not in sent[-1]
    assert events[-1]["human"] is True
    assert "I do not know" in events[-2]["text"]


def test_follow_up_carries_the_conversation():
    client, sent = fake_model([{"content": "Hello."}], [{"content": "Yes."}])
    session = ask(client, "Hi")[0]["session_id"]
    ask(client, "And?", session)
    assert [m["content"] for m in sent[1]["messages"][1:]] == ["Hi", "Hello.", "And?"]


def test_unknown_session_id_is_not_accepted():
    client, _ = fake_model([{"content": "Hello."}])
    assert ask(client, "Hi", "chosen-by-attacker")[0]["session_id"] != "chosen-by-attacker"


def test_missing_ollama_gives_a_clear_error():
    def refuse(request):
        raise httpx.ConnectError("refused")

    client = TestClient(create_app(Assistant(SHOP, "http://ollama", "m", httpx.MockTransport(refuse))))
    assert ask(client, "Hi")[-1] == {"type": "error", "code": "offline"}
    assert client.get("/health").json()["model_ready"] is False


def test_model_error_in_the_stream_is_reported():
    def broken(request):
        return httpx.Response(200, text='{"error": "out of memory"}')

    client = TestClient(create_app(Assistant(SHOP, "http://ollama", "m", httpx.MockTransport(broken))))
    assert ask(client, "Hi")[-1] == {"type": "error", "code": "failed"}


def test_empty_and_long_messages_are_rejected():
    client, _ = fake_model()
    assert client.post("/api/chat", json={"message": "   "}).status_code == 422
    assert client.post("/api/chat", json={"message": "x" * 501}).status_code == 422


def test_page_widget_and_every_picture_are_served():
    client, _ = fake_model()
    assert client.get("/").status_code == client.get("/chat.js").status_code == 200
    for product in SHOP.products.values():
        assert client.get("/" + SHOP.card(product)["image"]).status_code == 200
