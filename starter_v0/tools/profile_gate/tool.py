from __future__ import annotations

from typing import Any

from tools._shared import err


# Bốn trường bắt buộc để được phép chuyển từ node thu thập thông tin sang node tra cứu.
# Thứ tự trong list quyết định thứ tự ưu tiên khi hỏi lại: hỏi trường đứng trước trước.
REQUIRED_FIELDS = ["target_role", "current_level", "hours_per_week", "horizon_months"]

QUESTION_TOPIC = {
    "target_role": "muc tieu nghe nghiep",
    "current_level": "trinh do hien tai",
    "hours_per_week": "so gio hoc moi tuan",
    "horizon_months": "moc thoi gian",
}

SUGGESTED_QUESTION = {
    "target_role": "Bạn muốn hướng tới vai trò nào: ML engineer, data analyst, GenAI engineer, AI researcher hay AI product manager?",
    "current_level": "Hiện tại bạn đang ở mức nào — chưa biết lập trình, biết Python cơ bản, hay đã làm qua dự án ML?",
    "hours_per_week": "Mỗi tuần bạn dành được khoảng bao nhiêu giờ để học?",
    "horizon_months": "Bạn muốn đạt mục tiêu trong khoảng bao nhiêu tháng?",
}

VALID_LEVELS = ["beginner", "intermediate", "advanced"]


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, (int, float)) and value <= 0:
        return True
    return False


def check_learner_profile(
    target_role: str = "",
    current_level: str = "",
    hours_per_week: int | float | None = None,
    horizon_months: int | float | None = None,
    interests: str = "",
) -> dict[str, Any]:
    """Kiểm tra hồ sơ người học đã đủ điều kiện dựng lộ trình chưa.

    Tool deterministic, không gọi API ngoài. Trả về danh sách trường còn thiếu và
    gợi ý đúng MỘT câu hỏi tiếp theo, để agent gọi clarify thay vì đoán bừa.
    """
    try:
        profile = {
            "target_role": target_role,
            "current_level": current_level,
            "hours_per_week": hours_per_week,
            "horizon_months": horizon_months,
            "interests": interests,
        }

        missing = [field for field in REQUIRED_FIELDS if _is_missing(profile[field])]

        warnings: list[str] = []
        level = (current_level or "").strip().lower()
        if level and level not in VALID_LEVELS:
            warnings.append(
                f"current_level={current_level!r} khong thuoc {VALID_LEVELS}; se duoc coi la 'beginner'."
            )
        if not _is_missing(hours_per_week) and float(hours_per_week) > 60:
            warnings.append("hours_per_week > 60 kho duy tri; nen xac nhan lai voi nguoi dung.")
        if _is_missing(interests):
            warnings.append("Chua co tin hieu ve linh vuc quan tam; lo trinh se o muc tong quat.")

        next_field = missing[0] if missing else None
        total_hours = None
        if not missing:
            total_hours = round(float(hours_per_week) * float(horizon_months) * 4.345, 1)

        return {
            "tool": "check_learner_profile",
            "error": None,
            "is_complete": not missing,
            "missing_fields": missing,
            "next_question_topic": QUESTION_TOPIC.get(next_field) if next_field else None,
            "suggested_question": SUGGESTED_QUESTION.get(next_field) if next_field else None,
            "profile": profile,
            "total_study_hours_available": total_hours,
            "warnings": warnings,
            "message": (
                "Ho so du dieu kien dung lo trinh."
                if not missing
                else f"Thieu {len(missing)} truong bat buoc: {', '.join(missing)}. Hoi tung truong mot."
            ),
        }
    except Exception as exc:
        return err("check_learner_profile", exc)
