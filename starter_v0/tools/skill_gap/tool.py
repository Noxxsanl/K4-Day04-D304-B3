from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from tools._shared import ROOT, err, fold_text


CATALOG_PATH = ROOT / "data" / "roadmap_catalog.json"

LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


@lru_cache(maxsize=1)
def _catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _normalize_skills(known_skills: str) -> set[str]:
    if not known_skills:
        return set()
    raw = [part.strip() for part in known_skills.replace(";", ",").split(",")]
    return {fold_text(part).replace(" ", "_").replace("-", "_") for part in raw if part.strip()}


def compare_skill_gap(
    target_role: str = "",
    current_level: str = "beginner",
    known_skills: str = "",
) -> dict[str, Any]:
    """So khoảng cách giữa kỹ năng hiện có và kỹ năng cần cho vai trò mục tiêu."""
    try:
        catalog = _catalog()
        roles = catalog["roles"]
        role_key = fold_text(target_role or "").strip().replace(" ", "_").replace("-", "_")

        if role_key not in roles:
            return {
                "tool": "compare_skill_gap",
                "error": None,
                "target_role": target_role,
                "known_role": False,
                "supported_roles": sorted(roles.keys()),
                "missing_skills": [],
                "message": (
                    f"Khong co vai tro {target_role!r} trong catalog. "
                    f"Cac vai tro ho tro: {', '.join(sorted(roles))}. Hoi lai nguoi dung thay vi doan."
                ),
            }

        role = roles[role_key]
        have = _normalize_skills(known_skills)
        level_cap = LEVEL_ORDER.get((current_level or "beginner").strip().lower(), 0)

        missing: list[dict[str, Any]] = []
        already: list[str] = []
        for entry in role["skills"]:
            if entry["skill"] in have:
                already.append(entry["skill"])
                continue
            missing.append({
                "skill": entry["skill"],
                "level": entry["level"],
                "weight": entry["weight"],
                "reachable_now": LEVEL_ORDER.get(entry["level"], 0) <= level_cap + 1,
            })

        missing.sort(key=lambda item: (LEVEL_ORDER.get(item["level"], 9), -item["weight"]))
        coverage = round(len(already) / len(role["skills"]), 3) if role["skills"] else 0.0

        return {
            "tool": "compare_skill_gap",
            "error": None,
            "target_role": role_key,
            "role_label": role["label"],
            "known_role": True,
            "current_level": (current_level or "beginner").strip().lower(),
            "skills_have": already,
            "missing_skills": missing,
            "next_skills": [item["skill"] for item in missing if item["reachable_now"]][:3],
            "coverage": coverage,
            "catalog_id": catalog["catalog_id"],
            "message": (
                f"Dat {coverage:.0%} ky nang cua {role['label']}; con thieu {len(missing)} ky nang."
            ),
        }
    except Exception as exc:
        return err("compare_skill_gap", exc)
