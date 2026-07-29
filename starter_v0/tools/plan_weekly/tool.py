from __future__ import annotations

from typing import Any

from tools._shared import err


WEEKS_PER_MONTH = 4.345


def build_weekly_plan(
    stages: list[str] | None = None,
    hours_per_week: int | float = 0,
    horizon_months: int | float = 0,
    stage_hours: list[int] | None = None,
) -> dict[str, Any]:
    """Chia các giai đoạn học thành lịch theo tuần trong quỹ thời gian thực tế."""
    try:
        stages = [str(item).strip() for item in (stages or []) if str(item).strip()]
        if not stages:
            return {
                "tool": "build_weekly_plan",
                "error": "missing_stages",
                "message": "Chua co giai doan nao de lap lich. Xac dinh cac giai doan truoc khi goi tool nay.",
                "weeks": [],
            }

        hours_per_week = float(hours_per_week or 0)
        horizon_months = float(horizon_months or 0)
        if hours_per_week <= 0 or horizon_months <= 0:
            return {
                "tool": "build_weekly_plan",
                "error": "missing_time_budget",
                "message": "Thieu hours_per_week hoac horizon_months. Hoi lai nguoi dung, khong tu dat gia tri mac dinh.",
                "weeks": [],
            }

        total_weeks = max(1, int(round(horizon_months * WEEKS_PER_MONTH)))
        budget_hours = round(hours_per_week * total_weeks, 1)

        if stage_hours and len(stage_hours) == len(stages):
            weights = [max(1.0, float(value)) for value in stage_hours]
        else:
            weights = [1.0] * len(stages)
        weight_sum = sum(weights)

        required_hours = round(sum(weights), 1) if stage_hours else None

        weeks: list[dict[str, Any]] = []
        cursor = 1
        for index, (stage, weight) in enumerate(zip(stages, weights)):
            span = max(1, int(round(total_weeks * weight / weight_sum)))
            if index == len(stages) - 1:
                span = max(1, total_weeks - cursor + 1)
            end = min(total_weeks, cursor + span - 1)
            weeks.append({
                "stage_index": index + 1,
                "stage": stage,
                "week_start": cursor,
                "week_end": end,
                "weeks": end - cursor + 1,
                "hours_allocated": round((end - cursor + 1) * hours_per_week, 1),
            })
            cursor = end + 1
            if cursor > total_weeks:
                break

        warnings: list[str] = []
        if len(weeks) < len(stages):
            warnings.append(
                f"Chi xep duoc {len(weeks)}/{len(stages)} giai doan trong {total_weeks} tuan. "
                "Can noi horizon_months hoac bo bot giai doan."
            )
        if required_hours is not None and required_hours > budget_hours:
            warnings.append(
                f"Tong thoi luong yeu cau {required_hours}h vuot ngan sach {budget_hours}h. "
                "Nen tang hours_per_week, keo dai horizon, hoac cat giai doan."
            )
        if hours_per_week > 40:
            warnings.append("hours_per_week > 40 rat kho duy tri; nen xac nhan lai voi nguoi dung.")

        return {
            "tool": "build_weekly_plan",
            "error": None,
            "total_weeks": total_weeks,
            "hours_per_week": hours_per_week,
            "budget_hours": budget_hours,
            "required_hours": required_hours,
            "feasible": not warnings,
            "weeks": weeks,
            "warnings": warnings,
            "message": f"Lap lich {len(weeks)} giai doan trong {total_weeks} tuan ({budget_hours}h kha dung).",
        }
    except Exception as exc:
        return err("build_weekly_plan", exc)
