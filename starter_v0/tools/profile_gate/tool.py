from __future__ import annotations

import json
import re
from typing import Any

from tools._shared import err, fold_vi


# Thứ tự trong list = thứ tự ưu tiên hỏi lại. Mỗi entry là một "cổng" bắt buộc:
#   key      -> tên nhóm điều kiện
#   any_of   -> chỉ cần MỘT trường trong list có giá trị là qua cổng
#   report   -> tên trường đại diện ghi vào missing_fields / next_question_topic
REQUIRED_GATES: list[dict[str, Any]] = [
    {"key": "goal", "any_of": ["target_role", "target_outcome"], "report": "target_role"},
    {"key": "level", "any_of": ["current_level"], "report": "current_level"},
    {"key": "background", "any_of": ["programming_background", "math_background"], "report": "programming_background"},
    {"key": "time_budget", "any_of": ["hours_per_week"], "report": "hours_per_week"},
    {"key": "horizon", "any_of": ["horizon", "deadline"], "report": "horizon"},
]

NICE_TO_HAVE = ["budget_level", "language_preference", "learning_style", "domain_interest"]

KNOWN_FIELDS = {
    "target_role", "target_outcome", "current_level", "programming_background", "math_background",
    "hours_per_week", "horizon", "deadline", "budget_level", "language_preference",
    "learning_style", "prefers_project_first", "domain_interest", "hardware_constraint",
    "deliverable_format", "share_target",
}

# Người dùng trả lời "chưa biết" vẫn là chưa có dữ liệu để dựng lộ trình.
UNKNOWN_MARKERS = {
    "chua biet", "khong biet", "chua ro", "khong ro", "chua chac", "tuy", "tuy ban",
    "unknown", "n/a", "na", "none", "null", "?",
}

SUGGESTED_QUESTIONS = {
    "target_role": "Bạn muốn học AI để hướng tới công việc hay mục tiêu cụ thể nào (ví dụ ML engineer, data analyst, hay chỉ cần hiểu để dùng)?",
    "current_level": "Hiện tại bạn đang ở mức nào với AI/ML — mới bắt đầu, đã học qua vài khóa, hay đã làm project thật?",
    "programming_background": "Bạn đã code được đến đâu rồi (ví dụ Python cơ bản, đã dùng pandas/numpy), và nền toán của bạn thế nào?",
    "hours_per_week": "Mỗi tuần bạn dành được khoảng bao nhiêu giờ để học?",
    "horizon": "Bạn muốn đạt mục tiêu này trong bao lâu, hoặc có mốc thời gian nào cần kịp không?",
}


def _parse_hours(value: Any) -> float | None:
    """Chấp nhận 10, 10.5, '10', '10 giờ/tuần', '10-12h'. Trả None nếu không đọc được."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"\d+(?:[.,]\d+)?", value)
        if match:
            return float(match.group(0).replace(",", "."))
    return None


def _is_present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) > 0
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return False
        return fold_vi(text) not in UNKNOWN_MARKERS
    return bool(value)


def _coerce_profile(learner_profile: Any) -> dict[str, Any]:
    """Model đôi khi gửi profile dưới dạng chuỗi JSON — nhận cả hai kiểu."""
    if learner_profile is None:
        return {}
    if isinstance(learner_profile, dict):
        return learner_profile
    if isinstance(learner_profile, str):
        text = learner_profile.strip()
        if not text:
            return {}
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise TypeError("learner_profile JSON must decode to an object")
        return parsed
    raise TypeError(f"learner_profile must be an object or JSON string, got {type(learner_profile).__name__}")


def check_learner_profile(learner_profile: Any = None, **extra: Any) -> dict[str, Any]:
    """Deterministic gate: hồ sơ người học đã đủ để dựng lộ trình chưa."""
    try:
        profile = dict(_coerce_profile(learner_profile))
        # Cho phép model truyền phẳng: check_learner_profile(target_role="ML engineer", ...)
        for key, value in extra.items():
            if key in KNOWN_FIELDS and key not in profile:
                profile[key] = value

        invalid_fields: list[str] = []
        notes: list[str] = []

        hours_raw = profile.get("hours_per_week")
        hours = _parse_hours(hours_raw) if _is_present(hours_raw) else None
        if _is_present(hours_raw) and hours is None:
            invalid_fields.append("hours_per_week")
            notes.append("hours_per_week không đọc được thành số; coi như còn thiếu.")
        elif hours is not None and not (0 < hours <= 80):
            invalid_fields.append("hours_per_week")
            notes.append(f"hours_per_week={hours:g} nằm ngoài khoảng hợp lý 0–80; hỏi lại người dùng.")

        present: dict[str, Any] = {}
        for field, value in profile.items():
            if _is_present(value):
                present[field] = value
        for field in invalid_fields:
            present.pop(field, None)

        missing_fields: list[str] = []
        satisfied_gates: list[str] = []
        for gate in REQUIRED_GATES:
            if any(field in present for field in gate["any_of"]):
                satisfied_gates.append(gate["key"])
            else:
                missing_fields.append(gate["report"])

        unknown_fields = sorted(set(profile) - KNOWN_FIELDS)
        if unknown_fields:
            notes.append(f"Trường không thuộc learner_profile schema, bị bỏ qua: {', '.join(unknown_fields)}.")

        is_complete = not missing_fields
        next_question_topic = missing_fields[0] if missing_fields else None
        optional_missing = [field for field in NICE_TO_HAVE if field not in present]

        return {
            "tool": "profile_gate",
            "error": None,
            "is_complete": is_complete,
            "ready_for_research": is_complete,
            "missing_fields": missing_fields,
            "next_question_topic": next_question_topic,
            "suggested_question": SUGGESTED_QUESTIONS.get(next_question_topic or "", None),
            "provided_fields": sorted(present),
            "satisfied_gates": satisfied_gates,
            "optional_missing": optional_missing,
            "invalid_fields": invalid_fields,
            "hours_per_week_parsed": hours if "hours_per_week" not in invalid_fields else None,
            "notes": notes,
        }
    except Exception as exc:
        return err("profile_gate", exc)
