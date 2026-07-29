from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from tools._shared import err, fold_vi


CATALOG_PATH = Path(__file__).with_name("catalog.json")

LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}

# Người dùng gõ tiếng Việt tự nhiên; map về topic key của catalog.
TOPIC_ALIASES = {
    "python": "python", "lap trinh": "python", "programming": "python", "code": "python",
    "math": "math", "toan": "math", "dai so": "math", "linear algebra": "math",
    "xac suat": "math", "statistics": "math", "thong ke": "math",
    "ml": "ml", "machine learning": "ml", "hoc may": "ml",
    "deep learning": "deep_learning", "dl": "deep_learning", "hoc sau": "deep_learning",
    "neural network": "deep_learning", "mang no ron": "deep_learning",
    "nlp": "nlp", "ngon ngu": "nlp", "language model": "nlp",
    "cv": "cv", "computer vision": "cv", "thi giac may tinh": "cv", "xu ly anh": "cv",
    "mlops": "mlops", "deploy": "mlops", "trien khai": "mlops", "production": "mlops",
    "data analysis": "data_analysis", "phan tich du lieu": "data_analysis", "data analyst": "data_analysis",
    "genai": "genai", "generative ai": "genai", "llm": "genai", "ai tao sinh": "genai",
}

LEVEL_ALIASES = {
    "beginner": "beginner", "moi bat dau": "beginner", "co ban": "beginner", "newbie": "beginner",
    "so cap": "beginner", "chua biet gi": "beginner", "zero": "beginner",
    "intermediate": "intermediate", "trung cap": "intermediate", "trung binh": "intermediate",
    "da biet co ban": "intermediate",
    "advanced": "advanced", "nang cao": "advanced", "chuyen sau": "advanced", "expert": "advanced",
}

LANGUAGE_ALIASES = {
    "vi": "vi", "vietnamese": "vi", "tieng viet": "vi", "viet": "vi",
    "en": "en", "english": "en", "tieng anh": "en", "anh": "en",
    "any": "any", "bat ky": "any", "deu duoc": "any",
}

BUDGET_ALIASES = {
    "free": "free", "mien phi": "free", "0 dong": "free", "khong tra phi": "free",
    "paid": "paid", "tra phi": "paid", "co phi": "paid",
    "any": "any", "bat ky": "any", "deu duoc": "any", "co the tra phi": "any",
}


@lru_cache(maxsize=1)
def _load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _normalize(value: str | None, aliases: dict[str, str], default: str) -> str:
    if not value:
        return default
    folded = fold_vi(str(value)).strip()
    if folded in aliases:
        return aliases[folded]
    # khớp cụm dài trước để "computer vision" không bị "cv" nuốt mất
    for alias in sorted(aliases, key=len, reverse=True):
        if alias in folded:
            return aliases[alias]
    return default


def search_courses(
    topic: str = "",
    level: str = "",
    language: str = "any",
    budget_level: str = "any",
    max_results: int = 5,
) -> dict[str, Any]:
    """Tra catalog tài nguyên học AI cục bộ (deterministic, không gọi mạng)."""
    try:
        catalog = _load_catalog()
        courses: list[dict[str, Any]] = catalog["courses"]

        topic_key = _normalize(topic, TOPIC_ALIASES, "")
        level_key = _normalize(level, LEVEL_ALIASES, "")
        language_key = _normalize(language, LANGUAGE_ALIASES, "any")
        budget_key = _normalize(budget_level, BUDGET_ALIASES, "any")
        limit = max(1, min(int(max_results or 5), 20))

        applied = {
            "topic": topic_key or None,
            "level": level_key or None,
            "language": None if language_key == "any" else language_key,
            "budget_level": None if budget_key == "any" else budget_key,
        }
        unmatched: list[str] = []
        if topic and not topic_key:
            unmatched.append(f"topic={topic!r}")
        if level and not level_key:
            unmatched.append(f"level={level!r}")

        matched = courses
        if topic_key:
            matched = [item for item in matched if topic_key in item["topics"]]
        if level_key:
            matched = [item for item in matched if item["level"] == level_key]
        if language_key != "any":
            matched = [item for item in matched if item["language"] == language_key]
        if budget_key != "any":
            matched = [item for item in matched if item["price_type"] == budget_key]

        relaxed_filters: list[str] = []
        if not matched and (language_key != "any" or budget_key != "any"):
            # Không có kết quả thì nới ràng buộc mềm trước, KHÔNG bịa thêm khóa học.
            matched = [item for item in courses if (not topic_key or topic_key in item["topics"])]
            if level_key:
                matched = [item for item in matched if item["level"] == level_key]
            relaxed_filters = [
                name for name, value in (("language", language_key), ("budget_level", budget_key))
                if value != "any"
            ]

        matched = sorted(matched, key=lambda item: (LEVEL_ORDER.get(item["level"], 9), item["hours"]))
        items = [{
            "id": item["id"],
            "title": item["name"],
            "provider": item["provider"],
            "url": item["url"],
            "level": item["level"],
            "hours": item["hours"],
            "language": item["language"],
            "price_type": item["price_type"],
            "format": item["format"],
            "topics": item["topics"],
            "summary": item["notes"],
            "source": "demo_catalog",
            "is_demo_data": True,
        } for item in matched[:limit]]

        return {
            "tool": "courses",
            "error": None,
            "catalog_id": catalog["catalog_id"],
            "data_source": catalog["data_source"],
            "disclaimer": catalog["disclaimer"],
            "filters_applied": applied,
            "relaxed_filters": relaxed_filters,
            "unmatched_filters": unmatched,
            "total_matched": len(matched),
            "item_count": len(items),
            "items": items,
            "message": None if items else "Không có khóa học nào khớp bộ lọc trong catalog demo.",
        }
    except Exception as exc:
        return err("courses", exc)
