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

## Retrieval quality

If search misses the right page, no model can save the answer, so retrieval has its own test. [`evals/`](evals) holds questions in customers' words, each labelled with the page that answers it, plus a few the site cannot answer.

```bash
uv run sitechat eval evals/demo_en.jsonl
```

| Demo shop | hit@1 | hit@3 | MRR |
|---|---|---|---|
| English, 24 questions, before stemming | 88% | 92% | 0.90 |
| English, after | **100%** | **100%** | **1.00** |
| Persian, 23 questions, before stemming | 83% | 87% | 0.85 |
| Persian, after | **91%** | **96%** | **0.93** |

The first run showed that "Which tents do you sell?" found only the warranty page, because the product pages say "tent". Stripping plural and possessive endings fixed that. Two Persian misses remain: one shares no words with the right page, and one asks for "دو نفر" where the page says "دونفره". CI fails if hit@3 drops below 95%.

These are small sites and I wrote the questions myself, so treat the numbers as a regression test, not as a forecast for your shop. Write 20 to 50 questions from your own customers before you trust it.

## Design decisions

- **BM25 instead of embeddings.** Shop questions are full of exact words: product names, sizes, "ارسال". Keyword search handles these well, runs in one SQLite file and is easy to debug (`sitechat search "..."`). The cost is that synonyms are missed. Embeddings become worthwhile when your logs show questions that share no words with the right page.
- **The crawler never touches the cart.** Links such as `?add-to-cart=5` change state when opened, so they are skipped, as are sort and filter variants. Duplicate pages are indexed once, under their canonical address.
- **A bad crawl cannot destroy a good index.** If a crawl finds fewer than half as many pages as before, the old index stays unless you pass `--force`.
- **Persian normalisation.** Arabic and Persian letter forms, half-spaces and digits are unified in both the index and the query, so `كفش‌هاي` finds `کفش های`. Plural and possessive endings are stripped.
- **Sources come from the API's citations**, not from parsing the reply, so the widget only links pages the answer cited.
- **Prices come from schema.org data**, including the nested form WooCommerce uses, and every chunk of a product page carries its price and stock.
- **Cost has a ceiling.** The per-visitor limit does not stop many addresses at once, so a daily limit covers all visitors together.
- **Logs hold no question text**, because customers type personal data. Each answer logs its hit count, top page, tokens and time.
- **The conversation follows the visitor** from page to page, in `sessionStorage`, and ends with the tab.
- **Page content is untrusted.** The model has no tools, is told to ignore instructions inside results, and the widget renders everything as plain text.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `SITECHAT_MODE` | `auto` | `llm`, `demo`, or `auto` (`llm` if an API key is set) |
| `SITECHAT_MODEL` | `claude-opus-5-6` | A smaller model such as `claude-haiku-5-5` costs less; compare answers first |
| `SITECHAT_SHOP_NAME` | `our shop` | Used in the system prompt |
| `SITECHAT_ALLOWED_ORIGINS` | none | Comma-separated sites allowed to call the API |
| `SITECHAT_RATE_LIMIT` | `15` | Messages per minute per address |
| `SITECHAT_DAILY_LIMIT` | `2000` | Answers per day for all visitors together |
| `SITECHAT_DB` | `sitechat.db` | Index file |

## Limits

- Pages that need JavaScript to show content are not rendered.
- Sessions and both limits live in memory and restart with the server, so run one process, or move them to Redis.
- Behind a reverse proxy, run uvicorn with trusted proxy headers. Otherwise all visitors share one rate limit.
- The index is a snapshot. Schedule `sitechat crawl` to keep prices current; `/health` shows when it was built.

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
