from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from tools._shared import err, fold_vi


ROLES_PATH = Path(__file__).with_name("roles.json")

PRIORITY_LABEL = {1: "must_have", 2: "should_have", 3: "nice_to_have"}

# Nếu người dùng chỉ nói trình độ chung, suy ra kỹ năng đã có ở mức tối thiểu.
LEVEL_IMPLIED_SKILLS = {
    "beginner": [],
    "intermediate": ["python", "classical_ml"],
    "advanced": ["python", "classical_ml", "deep_learning", "model_evaluation"],
}
LEVEL_ALIASES = {
    "beginner": "beginner", "moi bat dau": "beginner", "co ban": "beginner", "newbie": "beginner",
    "chua biet gi": "beginner", "so cap": "beginner",
    "intermediate": "intermediate", "trung cap": "intermediate", "da lam project": "intermediate",
    "da hoc qua": "intermediate",
    "advanced": "advanced", "nang cao": "advanced", "chuyen sau": "advanced", "da di lam": "advanced",
}


@lru_cache(maxsize=1)
def _load_roles() -> dict[str, Any]:
    return json.loads(ROLES_PATH.read_text(encoding="utf-8"))


def _match_role(target_role: str, roles: list[dict[str, Any]]) -> dict[str, Any] | None:
    folded = fold_vi(target_role or "").strip()
    if not folded:
        return None
    for role in roles:
        if role["id"] == folded.replace(" ", "_"):
            return role
    # Alias dài khớp trước để "ai product manager" không rơi vào "product manager" của role khác.
    candidates: list[tuple[int, dict[str, Any]]] = []
    for role in roles:
        for alias in role["aliases"]:
            if alias in folded or folded in alias:
                candidates.append((len(alias), role))
    if candidates:
        return max(candidates, key=lambda pair: pair[0])[1]
    return None


def _canonical_skills(raw_skills: list[str], synonyms: dict[str, list[str]]) -> tuple[set[str], list[str]]:
    """Map chuỗi tự do của người dùng về skill id. Trả (skill_ids, phần không nhận ra)."""
    matched: set[str] = set()
    unrecognized: list[str] = []
    for raw in raw_skills:
        text = fold_vi(str(raw)).strip()
        if not text:
            continue
        hit = False
        for skill_id, terms in synonyms.items():
            if skill_id == text or any(term in text or text in term for term in terms):
                matched.add(skill_id)
                hit = True
        if not hit:
            unrecognized.append(str(raw))
    return matched, unrecognized


def _skills_from_profile(profile: dict[str, Any]) -> list[str]:
    fields = ["programming_background", "math_background", "current_level", "domain_interest", "skills"]
    collected: list[str] = []
    for field in fields:
        value = profile.get(field)
        if isinstance(value, str) and value.strip():
            collected.append(value)
        elif isinstance(value, list):
            collected.extend(str(item) for item in value)
    return collected


def analyze_skill_gap(
    target_role: str = "",
    current_skills: Any = None,
    learner_profile: Any = None,
) -> dict[str, Any]:
    """So khoảng cách giữa kỹ năng hiện có và bộ kỹ năng của vai trò mục tiêu."""
    try:
        catalog = _load_roles()
        roles: list[dict[str, Any]] = catalog["roles"]
        synonyms: dict[str, list[str]] = catalog["skill_synonyms"]

        profile: dict[str, Any] = {}
        if isinstance(learner_profile, str) and learner_profile.strip():
            parsed = json.loads(learner_profile)
            profile = parsed if isinstance(parsed, dict) else {}
        elif isinstance(learner_profile, dict):
            profile = learner_profile

        role_query = target_role or str(profile.get("target_role") or "")
        role = _match_role(role_query, roles)
        if role is None:
            return {
                "tool": "skill_gap",
                "error": "UnknownRole",
                "message": (
                    f"Không có vai trò khớp với {role_query!r} trong role catalog. "
                    "Hỏi lại người dùng hoặc chọn một trong available_roles."
                ),
                "available_roles": [{"id": item["id"], "label": item["label"]} for item in roles],
                "missing_skills": [],
            }

        raw_skills: list[str] = []
        if isinstance(current_skills, str) and current_skills.strip():
            text = current_skills.strip()
            if text.startswith("["):
                decoded = json.loads(text)
                raw_skills.extend(str(item) for item in decoded)
            else:
                raw_skills.extend(part for part in text.replace(";", ",").split(",") if part.strip())
        elif isinstance(current_skills, list):
            raw_skills.extend(str(item) for item in current_skills)
        raw_skills.extend(_skills_from_profile(profile))

        have, unrecognized = _canonical_skills(raw_skills, synonyms)

        notes: list[str] = []
        level_raw = fold_vi(str(profile.get("current_level") or "")).strip()
        level_key = next((value for alias, value in LEVEL_ALIASES.items() if alias and alias in level_raw), None)
        if level_key:
            implied = [skill for skill in LEVEL_IMPLIED_SKILLS[level_key] if skill not in have]
            if implied:
                have.update(implied)
                notes.append(
                    f"current_level={level_key!r} nên tạm coi đã có: {', '.join(implied)}. "
                    "Xác nhận lại với người dùng trước khi bỏ qua các kỹ năng này."
                )

        required = role["skills"]
        covered = [item for item in required if item["skill"] in have]
        missing = [item for item in required if item["skill"] not in have]
        missing.sort(key=lambda item: (item["priority"], item["skill"]))

        missing_out = [{
            "skill": item["skill"],
            "priority": item["priority"],
            "priority_label": PRIORITY_LABEL.get(item["priority"], "nice_to_have"),
            "topic": item["topic"],
            "why": item["why"],
        } for item in missing]

        return {
            "tool": "skill_gap",
            "error": None,
            "role_id": role["id"],
            "role_label": role["label"],
            "data_source": catalog["data_source"],
            "disclaimer": catalog["disclaimer"],
            "required_count": len(required),
            "covered_skills": sorted(item["skill"] for item in covered),
            "missing_skills": missing_out,
            "missing_count": len(missing_out),
            "coverage_ratio": round(len(covered) / len(required), 4) if required else 0.0,
            "focus_next": [item["skill"] for item in missing_out[:3]],
            "suggested_topics": list(dict.fromkeys(item["topic"] for item in missing_out[:3])),
            "unrecognized_input": unrecognized,
            "notes": notes,
        }
    except Exception as exc:
        return err("skill_gap", exc)
