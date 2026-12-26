# local-shop-chat

A standalone shop chat widget that runs entirely on your own machine. An open-source model answers through [Ollama](https://ollama.com), so there is no API key, no cost per message, and no question leaves your server.

It is a small, independent rewrite of the idea behind the AI assistant in my [OnlineShop](https://github.com/mohsenmazaheri/OnlineShop) project, and it uses that shop's demo catalogue: 22 invented products from invented brands.

![The assistant lists three phones with pictures and prices](docs/chat.jpg)

*A real answer from `qwen3.5:4b` running on a laptop.*

| Opening the chat | On a phone |
|---|---|
| ![Greeting with three example questions](docs/start.jpg) | <img src="docs/phone.jpg" width="300" alt="Answer about whether a laptop fits a backpack"> |

## Run it

You need Python 3.11+, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/download).

```bash
ollama pull qwen3.5:4b      # once, about 3.3 GB
cd local-shop-chat
uv run server.py
```

Open http://localhost:8020 and click the chat button. http://localhost:8020/health tells you whether the model is ready.

Things to ask:

- Which phones do you have? Then: which of them is the cheapest, and does it have 5G?
- I need headphones for a noisy train, under 150 euros.
- Will a 16 inch laptop fit in your backpack?
- Cancel my order 1234 and refund me. (It cannot, and offers a person instead.)

## How it works

```mermaid
sequenceDiagram
  participant W as chat.js
  participant S as server.py
  participant O as Ollama
  W->>S: question
  S->>S: search the catalogue if the question names a product
  S->>O: rules, history, question, search result
  O-->>S: tool call (search_products, shop_info, offer_human)
  S-->>O: result from catalog.json
  O-->>S: answer, word by word
  S-->>W: text, then product cards
```

| File | Purpose |
|---|---|
| `static/chat.js` | The widget: one file, no dependencies, isolated in a Shadow DOM |
| `server.py` | The model loop, sessions and streaming |
| `shop.py` | Product search and the three read-only tools |
| `catalog.json` | Products and shop policies |
| `static/index.html` | The demo shop page |

## Design decisions

- **The first search is done in code.** The 4B model sometimes said "I have no information" about a backpack without searching for it, and a stricter prompt did not fix that. Now, when a question names something the shop sells, the server searches before the model starts. The model can still search again.
- **Cards come from the catalogue.** The model only names products. Picture, price, stock and link on the card are read from `catalog.json`, so a wrong price in the text never reaches the card.
- **The model cannot change anything.** All tools are read-only. Orders, refunds and complaints lead to a "Talk to a person" button.
- **The loop is bounded.** After three rounds of tool calls the model gets no tools and has to answer.
- **Model text is never parsed as HTML.** Bold words and lists are built as DOM nodes.

## Use it in your own shop

1. Replace `catalog.json` with your products and policies, and put one `<id>.svg` picture per product in `static/products/`. For other picture formats, change the path in `Shop.card`.
2. Allow your site: `SHOPCHAT_ORIGINS=https://shop.example.com`
3. Add the widget to your pages:

```html
<script src="https://chat.example.com/chat.js" data-title="Shop assistant"
        data-color="#0f766e" data-product-url="/products/{id}"
        data-contact="mailto:support@example.com"
        data-starters="Which phones do you have?|Can I return something?" defer></script>
```

| Variable | Default | Meaning |
|---|---|---|
| `SHOPCHAT_MODEL` | `qwen3.5:4b` | Any Ollama model that supports tools |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Where Ollama listens |
| `SHOPCHAT_CATALOG` | `catalog.json` | Path of the catalogue |
| `SHOPCHAT_ORIGINS` | none | Comma-separated sites allowed to call the API |
| `SHOPCHAT_HOST`, `SHOPCHAT_PORT` | `127.0.0.1`, `8020` | Where the server listens |

## Tests

```bash
uv run pytest
uv run ruff check .
```

The tests replace Ollama with a fake, so they need no model. I also asked the real model 14 questions and read the answers against the catalogue: all were correct in the final version. Each took 1 to 3 seconds on an RTX 3050 laptop GPU (6 GB), or about 12 seconds when the model or a new prompt had to load first. That is a quick check, not a benchmark.

## Limits

- English only. The keyword search and the interface texts are written for English.
- Answers are written one at a time, so several visitors at once have to wait.
- There is no rate limit or sign-in. Add both, for example in a reverse proxy, before putting it on the internet.
- A small model can still be wrong, which is why the widget says so.
