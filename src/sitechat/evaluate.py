"""Measure retrieval on labelled questions: is the right page found, and how high?"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from .store import Index


@dataclass
class Scores:
    answerable: int = 0
    first: int = 0
    top3: int = 0
    reciprocal: float = 0.0
    unanswerable: int = 0
    correctly_empty: int = 0
    misses: list[str] = field(default_factory=list)

    def summary(self) -> str:
        n = self.answerable or 1
        rates = f"hit@1 {self.first / n:.0%}, hit@3 {self.top3 / n:.0%}, MRR {self.reciprocal / n:.2f}"
        lines = [f"{self.answerable} questions with an answer on the site: {rates}"]
        if self.unanswerable:
            lines.append(
                f"{self.unanswerable} without one: "
                f"{self.correctly_empty} returned nothing, as they should"
            )
        return "\n".join(lines + [f"  miss: {m}" for m in self.misses])


def evaluate(index: Index, path: Path) -> Scores:
    """Each line: {"question": ..., "pages": [page names]}. No pages means no answer exists."""
    scores = Scores()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        found = list(
            dict.fromkeys(
                hit.url.rstrip("/").rsplit("/", 1)[-1].removesuffix(".html")
                for hit in index.search(case["question"])
            )
        )
        if not case["pages"]:
            scores.unanswerable += 1
            scores.correctly_empty += not found
            continue
        rank = next((n for n, page in enumerate(found, 1) if page in case["pages"]), None)
        scores.answerable += 1
        scores.first += rank == 1
        scores.top3 += rank is not None and rank <= 3
        scores.reciprocal += 1 / rank if rank else 0
        if rank != 1:
            scores.misses.append(f"{case['question']} -> {', '.join(found[:3]) or 'nothing'}")
    return scores
