# site-chat-widget

A customer chat for any website. It crawls the site's own pages and products, answers questions from that content only, and links the pages each answer came from. Persian and English are supported. A WordPress plugin is included.

[توضیح فارسی](#فارسی)

![The widget on the English demo shop, running in demo mode](docs/demo-en.jpg)

<details>
<summary>The same widget in Persian, right to left</summary>

![The widget on the Persian demo shop, running in demo mode](docs/demo.jpg)

</details>

## Two chats in this repository

| | site-chat-widget (this page) | [local-shop-chat](local-shop-chat) |
|---|---|---|
| Answers from | Any website, by crawling it | A product catalogue file |
| Model | Claude, through the API | An open-source model on your own machine (Ollama) |
| Languages | Persian and English | English |

They share no code; each runs on its own.

[![The local chat lists three phones with pictures and prices](local-shop-chat/docs/chat.jpg)](local-shop-chat)

## Try it without an API key

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run sitechat index-dir demo_site_en --base-url http://127.0.0.1:8000/demo
uv run sitechat serve --demo demo_site_en
```

Open http://127.0.0.1:8000/demo/ and click the chat button. For the Persian shop, use `demo_site` in both commands. The demo shop is fictional.

Without credentials the server runs in **demo mode**: retrieval, streaming and the widget are real, but the reply quotes the best matching passage instead of calling a model.

For real answers, authenticate and restart in `llm` mode:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
SITECHAT_MODE=llm SITECHAT_SHOP_NAME="My shop" uv run sitechat serve --demo demo_site_en
```

## Use it on your site

1. Index the site: `uv run sitechat crawl https://shop.example.com`
2. Run the server with `SITECHAT_ALLOWED_ORIGINS=https://shop.example.com`
3. Add the widget, or install [`wordpress/site-chat`](wordpress/site-chat) and enter the server URL:

```html
<script src="https://chat.example.com/widget.js" data-lang="fa" data-title="پشتیبانی"
        data-color="#1f5d4c" data-suggestions="هزینه ارسال؟|شرایط مرجوعی؟" defer></script>
```

Only crawl sites you own or have permission to crawl.

## Docker

```bash
docker build -t site-chat .
docker run --rm -v sitechat:/data site-chat sitechat crawl https://shop.example.com
docker run -p 8000:8000 -v sitechat:/data -e ANTHROPIC_API_KEY -e SITECHAT_ALLOWED_ORIGINS=https://shop.example.com site-chat
```

## How it works

```mermaid
flowchart LR
  Site[Website] -->|robots.txt, sitemap, links| Crawler
  Crawler -->|text + JSON-LD products| Index[(SQLite FTS5)]
  Widget -->|question| API[FastAPI]
  API -->|BM25 search| Index
  API -->|passages as search_result blocks| Claude
  Claude -->|streamed text + citations| API
  API -->|SSE| Widget
```

## Design decisions

- **BM25 instead of embeddings.** Shop questions are full of exact words: product names, sizes, "ارسال". Keyword search handles these well, runs in one SQLite file and is easy to debug (`sitechat search "..."`). The cost is that synonyms are missed. Embeddings become worthwhile when your logs show questions that share no words with the right page.
- **Persian normalisation.** Arabic and Persian letter forms, half-spaces and digits are unified in both the index and the query, so `كفش‌هاي` finds `کفش های`.
- **Sources come from the API's citations**, not from parsing the reply, so the widget only links pages the answer cited.
- **Prices come from schema.org data**, and every chunk of a product page carries its price and stock.
- **Page content is untrusted.** The model has no tools, is told to ignore instructions inside results, and the widget renders everything as plain text.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `SITECHAT_MODE` | `auto` | `llm`, `demo`, or `auto` (`llm` if an API key is set) |
| `SITECHAT_MODEL` | `claude-opus-5-6` | A smaller model such as `claude-haiku-5-5` costs less; compare answers first |
| `SITECHAT_SHOP_NAME` | `our shop` | Used in the system prompt |
| `SITECHAT_ALLOWED_ORIGINS` | none | Comma-separated sites allowed to call the API |
| `SITECHAT_RATE_LIMIT` | `15` | Messages per minute per address |
| `SITECHAT_DB` | `sitechat.db` | Index file |

## Limits

- Pages that need JavaScript to show content are not rendered.
- Sessions and rate limits live in memory, so run one process, or move them to Redis.
- Behind a reverse proxy, run uvicorn with trusted proxy headers. Otherwise all visitors share one rate limit.
- The index is a snapshot. Schedule `sitechat crawl` to keep prices current.

## Tests

```bash
uv run pytest
uv run ruff check .
```

The tests need no API key. They run the real Anthropic SDK against a fake HTTP transport.

<div dir="rtl">

## فارسی

ویجت چت برای فروشگاه‌های اینترنتی که فقط از محتوا و محصولات خود سایت پاسخ می‌دهد و لینک صفحه منبع را نشان می‌دهد. برای اجرای دمو به کلید API نیاز نیست؛ سه دستور بخش اول را با پوشه `demo_site` اجرا کنید. ویجت مستقل دیگری هم در پوشه `local-shop-chat` هست که به انگلیسی و با مدل متن‌باز روی سیستم خودتان کار می‌کند. برای وردپرس، پوشه `wordpress/site-chat` را در `wp-content/plugins` کپی کنید و آدرس سرور را در تنظیمات وارد کنید. کلید API فقط روی سرور چت می‌ماند.

</div>

## License

MIT
