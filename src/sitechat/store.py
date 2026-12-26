"""SQLite FTS5 index: one file, no extra service, BM25 ranking."""

import json
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .extract import Page, chunk_text
from .text import index_text, query_terms

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY, url TEXT NOT NULL, title TEXT NOT NULL,
  body TEXT NOT NULL, product TEXT
);
CREATE INDEX IF NOT EXISTS chunks_url ON chunks(url);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(title, body);
"""


@dataclass(frozen=True)
class Hit:
    url: str
    title: str
    body: str
    product: dict | None
    score: float


def _product_line(product: dict) -> str:
    fields = ("name", "brand", "sku", "price", "currency", "availability")
    return " | ".join(f"{key}: {product[key]}" for key in fields if product.get(key))


class Index:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with closing(self._connect()) as db, db:
            db.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def replace_all(self, pages: Iterable[Page], allow_shrink: bool = True) -> int:
        """Rebuild in one transaction, so readers never see a half-built index."""
        pages = list(pages)
        if not pages:
            raise ValueError("refusing to replace the index with zero pages")
        new, old = len({p.url for p in pages}), self.page_count()
        if not allow_shrink and new < old / 2:
            raise ValueError(f"found only {new} pages, the current index has {old}")
        count = 0
        with closing(self._connect()) as db, db:
            db.execute("DELETE FROM chunks")
            db.execute("DELETE FROM chunks_fts")
            for page in pages:
                facts = _product_line(page.product) if page.product else ""
                for chunk in chunk_text(page.text) or [""]:
                    # Every chunk of a product page carries price and stock.
                    body = "\n".join(filter(None, [facts, chunk]))
                    if not body:
                        continue
                    row = db.execute(
                        "INSERT INTO chunks(url, title, body, product) VALUES (?, ?, ?, ?)",
                        (page.url, page.title, body,
                         json.dumps(page.product, ensure_ascii=False) if page.product else None),
                    )
                    db.execute(
                        "INSERT INTO chunks_fts(rowid, title, body) VALUES (?, ?, ?)",
                        (row.lastrowid, index_text(page.title), index_text(body)),
                    )
                    count += 1
        return count

    def search(self, query: str, limit: int = 6, per_page: int = 2) -> list[Hit]:
        terms = query_terms(query)
        if not terms:
            return []
        # Tokens are \w+ only and quoted, so user text cannot inject FTS syntax.
        match = " OR ".join(f'"{t}"*' if len(t) >= 3 else f'"{t}"' for t in terms)
        with closing(self._connect()) as db:
            rows = db.execute(
                """SELECT c.url, c.title, c.body, c.product, bm25(chunks_fts, 3.0, 1.0) AS rank
                   FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid
                   WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?""",
                (match, limit * 5),
            ).fetchall()
        hits: list[Hit] = []
        seen: dict[str, int] = {}
        for url, title, body, product, rank in rows:
            if seen.get(url, 0) >= per_page:
                continue  # keep one long page from filling the whole context
            seen[url] = seen.get(url, 0) + 1
            hits.append(Hit(url, title, body, json.loads(product) if product else None, -rank))
            if len(hits) == limit:
                break
        return hits

    def page_count(self) -> int:
        with closing(self._connect()) as db:
            return db.execute("SELECT count(DISTINCT url) FROM chunks").fetchone()[0]

    def count(self) -> int:
        with closing(self._connect()) as db:
            return db.execute("SELECT count(*) FROM chunks").fetchone()[0]
