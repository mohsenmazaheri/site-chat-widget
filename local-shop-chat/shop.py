"""The shop's data and the read-only tools the model may call."""

import json
import re
from pathlib import Path

STOP = set(
    "a an and any are at buy can do does for from good have how i in is it me my need of on or "
    "please product products sell shop some something than that the there this to under want "
    "what which with you your".split()
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search the shop's products. Returns names, prices and stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Key words, e.g. 'phone'"},
                    "max_price": {"type": "number", "description": "Highest price in EUR"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "shop_info",
            "description": "The shop's own text about one topic.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "enum": ["delivery", "returns", "warranty", "payment", "contact"],
                    }
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "offer_human",
            "description": "Offer the customer a person when the tools cannot answer or an order, "
            "refund or complaint is involved.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def _words(text: str) -> set[str]:
    """Lower-case words without plural endings, so "phones" finds "phone" but not "headphones"."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOP}


def price(value: float) -> str:
    return f"€{value:,.2f}"


class Shop:
    def __init__(self, path: Path):
        data = json.loads(path.read_text(encoding="utf-8"))
        self.name: str = data["name"]
        self.info: dict[str, str] = data["info"]
        self.products: dict[str, dict] = {p["id"]: p for p in data["products"]}
        self.categories = sorted({p["category"] for p in data["products"]})
        self._index = {
            p["id"]: (
                _words(f"{p['name']} {p['category']} {p['brand']}"),
                _words(p["description"] + " " + " ".join(f"{k} {v}" for k, v in p["specs"].items())),
            )
            for p in data["products"]
        }

    def search(self, query: str, max_price: float | None = None, limit: int = 6) -> list[dict]:
        wanted = _words(query)
        scored = []
        for product_id, (strong, weak) in self._index.items():
            product = self.products[product_id]
            score = 3 * len(wanted & strong) + len(wanted & (weak - strong))
            if (score or not wanted) and (max_price is None or product["price"] <= max_price):
                scored.append((-score, product["price"], product_id))
        return [self.products[product_id] for _, _, product_id in sorted(scored)[:limit]]

    def mentioned(self, question: str) -> list[dict]:
        """Products whose name, brand or category shares a word with the question."""
        words = _words(question)
        return [p for p in self.search(question) if words & self._index[p["id"]][0]]

    def lines(self, products: list[dict]) -> str:
        return "\n".join(self._line(p) for p in products)

    def call(self, name: str, args: object) -> tuple[str, list[dict]]:
        """Run one tool. The arguments come from a model, so nothing about them is trusted."""
        args = args if isinstance(args, dict) else {}
        if name == "search_products":
            limit = args.get("max_price")
            if isinstance(limit, str):
                match = re.search(r"\d+(\.\d+)?", limit)
                limit = float(match[0]) if match else None
            if isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit <= 0:
                limit = None
            found = self.search(str(args.get("query", "")), limit)
            if not found:
                return "No product found.", []
            return self.lines(found), found
        if name == "shop_info":
            topic = str(args.get("topic", ""))
            return self.info.get(topic, f"Unknown topic. Topics: {', '.join(self.info)}"), []
        if name == "offer_human":
            return f"The customer now sees a contact button. {self.info['contact']}", []
        return f"Unknown tool: {name}", []

    @staticmethod
    def _line(p: dict) -> str:
        stock = "in stock" if p["stock"] else "OUT OF STOCK"
        specs = ", ".join(f"{k}: {v}" for k, v in p["specs"].items())
        return f"{p['name']} | {price(p['price'])} | {stock} | {p['description']} | {specs}"

    def card(self, p: dict) -> dict:
        return {
            "id": p["id"], "name": p["name"], "price": price(p["price"]),
            "in_stock": p["stock"] > 0, "image": f"static/products/{p['id']}.svg",
        }

    def named_in(self, answer: str, found: dict[str, dict]) -> list[dict]:
        """Cards for the found products that the answer names, in the order it names them."""
        text = answer.lower()
        places = []
        for p in found.values():
            # Models shorten names: "Orvia X1 Smartphone, 128 GB" becomes "Orvia X1 Smartphone".
            name = p["name"].split(",")[0].split(" (")[0].lower()
            if name in text:
                places.append((text.index(name), p))
        return [self.card(p) for _, p in sorted(places, key=lambda x: x[0])][:4]
