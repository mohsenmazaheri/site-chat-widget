import argparse
import logging
import sys
from pathlib import Path

from .config import Settings
from .crawler import crawl, load_directory
from .evaluate import evaluate
from .store import Index


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Persian output on Windows consoles
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    parser = argparse.ArgumentParser(prog="sitechat")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("crawl", help="crawl a website and rebuild the index")
    p.add_argument("url")
    p.add_argument("--max-pages", type=int, default=200)
    p.add_argument("--force", action="store_true",
                   help="replace the index even if this crawl found less than half as many pages")
    p.add_argument("--delay", type=float, default=0.3, help="seconds between requests")

    p = commands.add_parser("index-dir", help="index a folder of .html files")
    p.add_argument("directory", type=Path)
    p.add_argument("--base-url", required=True)

    p = commands.add_parser("search", help="show what retrieval returns for a question")
    p.add_argument("query")

    p = commands.add_parser("eval", help="measure retrieval on a JSONL file of labelled questions")
    p.add_argument("questions", type=Path)

    p = commands.add_parser("serve", help="run the chat API")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--demo", type=Path, metavar="DIR", help="also serve DIR at /demo")

    args = parser.parse_args()
    settings = Settings.from_env()

    if args.command == "serve":
        import uvicorn

        from .app import create_app

        uvicorn.run(create_app(settings, demo_dir=args.demo), host=args.host, port=args.port)
        return

    index = Index(settings.db_path)
    if args.command == "search":
        for hit in index.search(args.query):
            print(f"{hit.score:6.2f}  {hit.title}  {hit.url}")
        return
    if args.command == "eval":
        print(evaluate(index, args.questions).summary())
        return

    pages = list(
        crawl(args.url, args.max_pages, args.delay)
        if args.command == "crawl"
        else load_directory(args.directory, args.base_url)
    )
    if not pages:
        sys.exit("No readable pages found; the existing index was left unchanged.")
    products = sum(1 for p in pages if p.product)
    try:
        chunks = index.replace_all(pages, allow_shrink=args.command == "index-dir" or args.force)
    except ValueError as exc:
        sys.exit(f"Index left unchanged: {exc}. Use --force if this is right.")
    print(f"Indexed {len(pages)} pages ({products} products) into {chunks} chunks.")
