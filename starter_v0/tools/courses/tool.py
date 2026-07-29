from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from tools._shared import ROOT, err, terms


CATALOG_PATH = ROOT / "data" / "roadmap_catalog.json"

LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


@lru_cache(maxsize=1)
def _catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def search_courses(
    topic: str = "",
    level: str = "any",
    language: str = "any",
    budget: str = "any",
    max_results: int = 5,
) -> dict[str, Any]:
    """Tìm khóa học/tài nguyên trong catalog demo local theo chủ đề và ràng buộc."""
    try:
        catalog = _catalog()
        query_terms = terms(topic)
        wanted_level = (level or "any").strip().lower()
        wanted_language = (language or "any").strip().lower()
        wanted_budget = (budget or "any").strip().lower()

        hits: list[dict[str, Any]] = []
        for course in catalog["courses"]:
            if wanted_level != "any" and course["level"] != wanted_level:
                continue
            if wanted_language != "any" and course["language"] != wanted_language:
                continue
            if wanted_budget != "any" and course["budget"] != wanted_budget:
                continue

            haystack = terms(" ".join([course["topic"], course["title"], " ".join(course["tags"])]))
            score = len(query_terms & haystack)
            if course["topic"] == (topic or "").strip().lower():
                score += 5
            if query_terms and score <= 0:
                continue

            hits.append({**course, "score": score})

        hits.sort(key=lambda item: (-item["score"], LEVEL_ORDER.get(item["level"], 9), item["hours"]))
        limit = max(1, min(int(max_results or 5), 20))
        items = [
            {
                "id": item["id"],
                "title": item["title"],
                "provider": item["provider"],
                "topic": item["topic"],
                "level": item["level"],
                "language": item["language"],
                "budget": item["budget"],
                "hours": item["hours"],
                "url": item["url"],
            }
            for item in hits[:limit]
        ]

        return {
            "tool": "search_courses",
            "error": None,
            "query": {"topic": topic, "level": wanted_level, "language": wanted_language, "budget": wanted_budget},
            "items": items,
            "item_count": len(items),
            "total_matched": len(hits),
            "catalog_id": catalog["catalog_id"],
            "data_disclaimer": catalog["disclaimer"],
            "message": (
                f"Tim thay {len(hits)} khoa hoc phu hop, tra ve {len(items)}."
                if hits
                else "Khong co khoa hoc nao khop rang buoc. Goi y noi mot rang buoc (level, language hoac budget)."
            ),
        }
    except Exception as exc:
        return err("search_courses", exc)
