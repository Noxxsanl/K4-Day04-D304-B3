from __future__ import annotations

import json
import math
import re
from typing import Any

from tools._shared import err, fold_vi


WEEKS_PER_MONTH = 4.345
MAX_WEEKS = 260  # ~5 năm; chặn input vô lý thay vì sinh lịch khổng lồ
SUSTAINABLE_HOURS = 40  # trên mức này thì cảnh báo, không chặn


def _parse_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"\d+(?:[.,]\d+)?", value)
        if match:
            return float(match.group(0).replace(",", "."))
    return None


def _parse_horizon_weeks(horizon: Any) -> tuple[int | None, str | None]:
    """'6 tháng' / '12 tuần' / '1 năm' / 24 -> số tuần. Trả (weeks, note)."""
    if horizon is None or (isinstance(horizon, str) and not horizon.strip()):
        return None, None
    if isinstance(horizon, (int, float)) and not isinstance(horizon, bool):
        return max(1, int(round(float(horizon)))), "horizon dạng số được hiểu là số TUẦN."
    if not isinstance(horizon, str):
        return None, f"Không đọc được horizon kiểu {type(horizon).__name__}."

    folded = fold_vi(horizon)
    amount = _parse_number(folded)
    if amount is None:
        return None, f"Không tìm thấy con số trong horizon {horizon!r}."
    if any(unit in folded for unit in ("nam", "year")):
        weeks = amount * 52
    elif any(unit in folded for unit in ("thang", "month")):
        weeks = amount * WEEKS_PER_MONTH
    elif any(unit in folded for unit in ("tuan", "week")):
        weeks = amount
    elif any(unit in folded for unit in ("ngay", "day")):
        weeks = amount / 7
    else:
        return int(round(amount)), f"horizon {horizon!r} không có đơn vị rõ ràng; mặc định hiểu là TUẦN."
    return max(1, int(round(weeks))), None


def _coerce_stages(stages: Any) -> list[Any]:
    if stages is None:
        return []
    if isinstance(stages, str):
        text = stages.strip()
        if not text:
            return []
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise TypeError("stages JSON must decode to an array")
        return parsed
    if isinstance(stages, list):
        return stages
    raise TypeError(f"stages must be an array or JSON string, got {type(stages).__name__}")


def build_weekly_plan(
    stages: Any = None,
    hours_per_week: Any = 0,
    horizon: Any = None,
    start_week: int = 1,
) -> dict[str, Any]:
    """Chia các giai đoạn lộ trình thành lịch theo tuần dựa trên quỹ giờ thực tế."""
    try:
        raw_stages = _coerce_stages(stages)
        budget = _parse_number(hours_per_week)
        warnings: list[str] = []
        notes: list[str] = []

        if budget is None or budget <= 0:
            return {
                "tool": "plan_weekly",
                "error": "InvalidArgument",
                "message": "hours_per_week phải là số dương. Hỏi lại người dùng quỹ giờ mỗi tuần trước khi dựng lịch.",
                "weeks": [],
            }
        if budget > SUSTAINABLE_HOURS:
            warnings.append(
                f"hours_per_week={budget:g} vượt {SUSTAINABLE_HOURS}h — lịch dựng theo đúng con số này, "
                "nhưng nên xác nhận lại với người dùng vì khó duy trì."
            )

        horizon_weeks, horizon_note = _parse_horizon_weeks(horizon)
        if horizon_note:
            notes.append(horizon_note)
        if horizon_weeks is not None and horizon_weeks > MAX_WEEKS:
            horizon_weeks = MAX_WEEKS
            notes.append(f"horizon bị giới hạn ở {MAX_WEEKS} tuần.")

        clean_stages: list[dict[str, Any]] = []
        invalid_stages: list[dict[str, Any]] = []
        for index, stage in enumerate(raw_stages):
            if not isinstance(stage, dict):
                invalid_stages.append({"index": index, "reason": "stage phải là object"})
                continue
            name = str(stage.get("name") or stage.get("title") or f"Giai đoạn {index + 1}").strip()
            est = _parse_number(stage.get("est_hours", stage.get("hours")))
            if est is None or est <= 0:
                invalid_stages.append({"index": index, "name": name, "reason": "thiếu est_hours dương"})
                continue
            clean_stages.append({
                "name": name,
                "est_hours": float(est),
                "goal": stage.get("goal") or stage.get("outcome") or "",
            })

        if invalid_stages:
            warnings.append(f"{len(invalid_stages)} giai đoạn bị bỏ qua vì thiếu est_hours hợp lệ.")
        if not clean_stages:
            return {
                "tool": "plan_weekly",
                "error": "InvalidArgument",
                "message": "Không có giai đoạn hợp lệ. Mỗi phần tử của stages cần {name, est_hours}.",
                "invalid_stages": invalid_stages,
                "weeks": [],
            }

        total_hours = sum(stage["est_hours"] for stage in clean_stages)
        weeks_needed = math.ceil(total_hours / budget)
        if weeks_needed > MAX_WEEKS:
            return {
                "tool": "plan_weekly",
                "error": "PlanTooLong",
                "message": f"Lộ trình cần {weeks_needed} tuần với {budget:g}h/tuần, vượt giới hạn {MAX_WEEKS} tuần.",
                "total_hours": total_hours,
                "weeks": [],
            }

        # Rải tuần tự: mỗi tuần lấp đầy budget giờ, có thể ghép 2 giai đoạn trong cùng một tuần.
        weeks: list[dict[str, Any]] = []
        stage_spans: list[dict[str, Any]] = []
        week_index = max(1, int(start_week or 1))
        remaining_in_week = budget
        current: dict[str, Any] = {"week": week_index, "blocks": [], "hours": 0.0}

        for stage in clean_stages:
            remaining_in_stage = stage["est_hours"]
            span_start = current["week"]
            while remaining_in_stage > 1e-9:
                take = min(remaining_in_week, remaining_in_stage)
                current["blocks"].append({"stage": stage["name"], "hours": round(take, 2), "goal": stage["goal"]})
                current["hours"] = round(current["hours"] + take, 2)
                remaining_in_stage -= take
                remaining_in_week -= take
                if remaining_in_week <= 1e-9 and remaining_in_stage > 1e-9:
                    weeks.append(current)
                    week_index += 1
                    current = {"week": week_index, "blocks": [], "hours": 0.0}
                    remaining_in_week = budget
            stage_spans.append({
                "stage": stage["name"],
                "est_hours": stage["est_hours"],
                "start_week": span_start,
                "end_week": current["week"],
                "weeks": current["week"] - span_start + 1,
            })
            if remaining_in_week <= 1e-9:
                weeks.append(current)
                week_index += 1
                current = {"week": week_index, "blocks": [], "hours": 0.0}
                remaining_in_week = budget

        if current["blocks"]:
            weeks.append(current)

        last_week = weeks[-1]["week"] if weeks else 0
        fits_horizon: bool | None = None
        overflow_weeks = 0
        suggestion: str | None = None
        if horizon_weeks is not None:
            overflow_weeks = max(0, last_week - horizon_weeks)
            fits_horizon = overflow_weeks == 0
            if not fits_horizon:
                extra_hours = math.ceil(total_hours / horizon_weeks * 10) / 10
                warnings.append(
                    f"Lộ trình cần {last_week} tuần nhưng horizon chỉ có {horizon_weeks} tuần "
                    f"(thiếu {overflow_weeks} tuần)."
                )
                suggestion = (
                    f"Nới đúng MỘT ràng buộc: tăng lên ~{extra_hours:g}h/tuần, "
                    f"kéo dài mốc thêm {overflow_weeks} tuần, hoặc bỏ bớt giai đoạn cuối."
                )

        return {
            "tool": "plan_weekly",
            "error": None,
            "hours_per_week": budget,
            "horizon_weeks": horizon_weeks,
            "total_hours": round(total_hours, 2),
            "weeks_needed": weeks_needed,
            "last_week": last_week,
            "fits_horizon": fits_horizon,
            "overflow_weeks": overflow_weeks,
            "stage_spans": stage_spans,
            "invalid_stages": invalid_stages,
            "weeks": weeks,
            "warnings": warnings,
            "notes": notes,
            "suggestion": suggestion,
        }
    except Exception as exc:
        return err("plan_weekly", exc)
