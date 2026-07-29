"""Quicktest cho các tool mới của nhóm (role B).

Gọi thẳng implementation qua TOOL_FUNCTIONS, đúng gate "Core smoke test cho tool mới
bắt buộc" ở TOOL-SETUP.md mục 4. Tất cả tool ở đây là deterministic: không cần API key,
không gọi mạng, không tốn quota.

    python scripts/quicktest_new_tools.py
    python scripts/quicktest_new_tools.py --only profile_gate
    python scripts/quicktest_new_tools.py --verbose

Exit code 0 = tất cả PASS.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Console Windows mặc định là cp1252 -> tên case tiếng Việt sẽ làm crash script.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

from env_loader import load_lab_env  # noqa: E402

load_lab_env(ROOT)

from tools import TOOL_FUNCTIONS  # noqa: E402


Check = tuple[str, Callable[[dict[str, Any]], bool]]


def _summary(result: dict[str, Any]) -> str:
    keys = ("error", "is_complete", "missing_fields", "next_question_topic", "item_count",
            "weeks_needed", "fits_horizon", "role_id", "missing_count", "coverage_ratio")
    picked = {key: result[key] for key in keys if key in result}
    if "message" in result and result.get("error"):
        picked["message"] = result["message"]
    return json.dumps(picked, ensure_ascii=False, default=str)


CASES: list[dict[str, Any]] = [
    # ---------------- profile_gate ----------------
    {
        "tool": "profile_gate",
        "name": "hồ sơ rỗng -> thiếu cả 5 cổng, hỏi mục tiêu trước",
        "kwargs": {"learner_profile": {}},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("is_complete False", lambda r: r["is_complete"] is False),
            ("missing 5 fields", lambda r: len(r["missing_fields"]) == 5),
            ("hỏi target_role trước", lambda r: r["next_question_topic"] == "target_role"),
            ("có suggested_question", lambda r: bool(r["suggested_question"])),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "đủ 5 cổng -> is_complete True",
        "kwargs": {"learner_profile": {
            "target_role": "ML engineer", "current_level": "beginner",
            "programming_background": "Python cơ bản", "hours_per_week": 10, "horizon": "6 tháng",
        }},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("is_complete True", lambda r: r["is_complete"] is True),
            ("missing_fields rỗng", lambda r: r["missing_fields"] == []),
            ("next_question_topic None", lambda r: r["next_question_topic"] is None),
            ("hours parse = 10", lambda r: r["hours_per_week_parsed"] == 10.0),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "thiếu giờ/tuần + mốc -> ưu tiên hỏi hours_per_week",
        "kwargs": {"learner_profile": {
            "target_role": "data analyst", "current_level": "beginner", "math_background": "toán phổ thông",
        }},
        "checks": [
            ("is_complete False", lambda r: r["is_complete"] is False),
            ("thiếu hours_per_week", lambda r: "hours_per_week" in r["missing_fields"]),
            ("thiếu horizon", lambda r: "horizon" in r["missing_fields"]),
            ("hỏi hours trước", lambda r: r["next_question_topic"] == "hours_per_week"),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "'chưa biết' và chuỗi rỗng tính là chưa có",
        "kwargs": {"learner_profile": {
            "target_role": "ML engineer", "current_level": "chưa biết",
            "programming_background": "  ", "hours_per_week": 10, "horizon": "6 tháng",
        }},
        "checks": [
            ("is_complete False", lambda r: r["is_complete"] is False),
            ("thiếu current_level", lambda r: "current_level" in r["missing_fields"]),
            ("thiếu background", lambda r: "programming_background" in r["missing_fields"]),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "nhận chuỗi JSON + parse '10 giờ/tuần'",
        "kwargs": {"learner_profile": json.dumps({
            "target_role": "ML engineer", "current_level": "beginner",
            "programming_background": "Python", "hours_per_week": "10 giờ/tuần", "deadline": "31/12/2026",
        }, ensure_ascii=False)},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("is_complete True", lambda r: r["is_complete"] is True),
            ("hours parse = 10", lambda r: r["hours_per_week_parsed"] == 10.0),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "hours_per_week vô lý -> invalid_fields, vẫn tính là thiếu",
        "kwargs": {"learner_profile": {
            "target_role": "ML engineer", "current_level": "beginner",
            "programming_background": "Python", "hours_per_week": 500, "horizon": "6 tháng",
        }},
        "checks": [
            ("invalid_fields có hours", lambda r: "hours_per_week" in r["invalid_fields"]),
            ("is_complete False", lambda r: r["is_complete"] is False),
            ("có note giải thích", lambda r: len(r["notes"]) > 0),
        ],
    },
    {
        "tool": "profile_gate",
        "name": "input sai kiểu -> trả lỗi như dữ liệu, không raise",
        "kwargs": {"learner_profile": 42},
        "checks": [
            ("error không None", lambda r: r["error"] is not None),
            ("có message", lambda r: bool(r.get("message"))),
        ],
    },
    # ---------------- courses ----------------
    {
        "tool": "courses",
        "name": "lọc ml + beginner + free",
        "kwargs": {"topic": "ml", "level": "beginner", "budget_level": "free", "max_results": 3},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("có kết quả", lambda r: r["item_count"] > 0),
            ("tôn trọng max_results", lambda r: r["item_count"] <= 3),
            ("đúng level", lambda r: all(item["level"] == "beginner" for item in r["items"])),
            ("đúng free", lambda r: all(item["price_type"] == "free" for item in r["items"])),
            ("item nào cũng có url", lambda r: all(item["url"] for item in r["items"])),
            ("đánh dấu dữ liệu demo", lambda r: all(item["is_demo_data"] for item in r["items"])),
            ("có disclaimer", lambda r: "DEMO" in r["disclaimer"].upper()),
        ],
    },
    {
        "tool": "courses",
        "name": "chủ đề tiếng Việt 'thị giác máy tính' -> topic cv",
        "kwargs": {"topic": "thị giác máy tính", "max_results": 5},
        "checks": [
            ("map đúng topic cv", lambda r: r["filters_applied"]["topic"] == "cv"),
            ("có kết quả", lambda r: r["item_count"] > 0),
            ("mọi item thuộc cv", lambda r: all("cv" in item["topics"] for item in r["items"])),
        ],
    },
    {
        "tool": "courses",
        "name": "tài liệu tiếng Việt",
        "kwargs": {"topic": "ml", "language": "vi"},
        "checks": [
            ("có kết quả vi", lambda r: r["item_count"] > 0),
            ("đúng ngôn ngữ", lambda r: all(item["language"] == "vi" for item in r["items"])),
        ],
    },
    {
        "tool": "courses",
        "name": "bộ lọc quá chặt -> nới ràng buộc mềm, không bịa khóa học",
        "kwargs": {"topic": "cv", "level": "advanced", "language": "vi", "budget_level": "paid"},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("có ghi relaxed_filters", lambda r: len(r["relaxed_filters"]) > 0),
            ("vẫn đúng level yêu cầu", lambda r: all(item["level"] == "advanced" for item in r["items"])),
        ],
    },
    {
        "tool": "courses",
        "name": "topic không tồn tại -> rỗng + message, không crash",
        "kwargs": {"topic": "nau an"},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("ghi nhận filter không khớp", lambda r: len(r["unmatched_filters"]) > 0),
        ],
    },
    # ---------------- plan_weekly ----------------
    {
        "tool": "plan_weekly",
        "name": "3 giai đoạn / 10h tuần / 6 tháng -> vừa mốc",
        "kwargs": {
            "stages": [
                {"name": "Nền tảng Python + toán", "est_hours": 40, "goal": "Viết được script xử lý dữ liệu"},
                {"name": "Machine learning cơ bản", "est_hours": 60, "goal": "Hoàn thành 1 project tabular"},
                {"name": "Deep learning + portfolio", "est_hours": 80, "goal": "2 project công khai"},
            ],
            "hours_per_week": 10,
            "horizon": "6 tháng",
        },
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("tổng 180 giờ", lambda r: r["total_hours"] == 180),
            ("cần 18 tuần", lambda r: r["weeks_needed"] == 18),
            ("sinh đủ 18 tuần", lambda r: len(r["weeks"]) == 18),
            ("kịp mốc 26 tuần", lambda r: r["fits_horizon"] is True),
            ("có stage_spans", lambda r: len(r["stage_spans"]) == 3),
            ("tuần nào cũng <= quỹ giờ", lambda r: all(week["hours"] <= 10 + 1e-9 for week in r["weeks"])),
        ],
    },
    {
        "tool": "plan_weekly",
        "name": "quỹ giờ quá ít -> cảnh báo vượt mốc + gợi ý nới 1 ràng buộc",
        "kwargs": {
            "stages": [{"name": "ML cơ bản", "est_hours": 120}, {"name": "Deep learning", "est_hours": 120}],
            "hours_per_week": 3,
            "horizon": "3 tháng",
        },
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("không kịp mốc", lambda r: r["fits_horizon"] is False),
            ("overflow > 0", lambda r: r["overflow_weeks"] > 0),
            ("có warning", lambda r: len(r["warnings"]) > 0),
            ("có suggestion", lambda r: bool(r["suggestion"])),
        ],
    },
    {
        "tool": "plan_weekly",
        "name": "thiếu hours_per_week -> lỗi như dữ liệu, không đoán",
        "kwargs": {"stages": [{"name": "ML", "est_hours": 40}], "hours_per_week": 0},
        "checks": [
            ("error không None", lambda r: r["error"] is not None),
            ("weeks rỗng", lambda r: r["weeks"] == []),
        ],
    },
    {
        "tool": "plan_weekly",
        "name": "stage thiếu est_hours -> bỏ qua + ghi invalid_stages",
        "kwargs": {
            "stages": [{"name": "Hợp lệ", "est_hours": 20}, {"name": "Thiếu giờ"}],
            "hours_per_week": 10,
        },
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("ghi nhận 1 stage hỏng", lambda r: len(r["invalid_stages"]) == 1),
            ("vẫn dựng được lịch", lambda r: r["weeks_needed"] == 2),
            ("có warning", lambda r: len(r["warnings"]) > 0),
        ],
    },
    {
        "tool": "plan_weekly",
        "name": "horizon '12 tuần' + stages dạng chuỗi JSON",
        "kwargs": {
            "stages": json.dumps([{"name": "A", "est_hours": 50}], ensure_ascii=False),
            "hours_per_week": "5 giờ",
            "horizon": "12 tuần",
        },
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("horizon = 12 tuần", lambda r: r["horizon_weeks"] == 12),
            ("cần 10 tuần", lambda r: r["weeks_needed"] == 10),
            ("kịp mốc", lambda r: r["fits_horizon"] is True),
        ],
    },
    # ---------------- skill_gap ----------------
    {
        "tool": "skill_gap",
        "name": "ML engineer với python+sql -> thiếu classical_ml",
        "kwargs": {"target_role": "ML engineer", "current_skills": ["python", "sql"]},
        "checks": [
            ("error is None", lambda r: r["error"] is None),
            ("khớp role", lambda r: r["role_id"] == "ml_engineer"),
            ("python đã có", lambda r: "python" in r["covered_skills"]),
            ("thiếu classical_ml", lambda r: any(item["skill"] == "classical_ml" for item in r["missing_skills"])),
            ("must_have đứng trước", lambda r: r["missing_skills"][0]["priority"] == 1),
            ("có focus_next", lambda r: 0 < len(r["focus_next"]) <= 3),
            ("suggested_topics dùng được cho courses", lambda r: len(r["suggested_topics"]) > 0),
        ],
    },
    {
        "tool": "skill_gap",
        "name": "alias tiếng Việt 'phân tích dữ liệu' -> data_analyst",
        "kwargs": {"target_role": "phân tích dữ liệu", "current_skills": "excel, sql"},
        "checks": [
            ("khớp data_analyst", lambda r: r["role_id"] == "data_analyst"),
            ("nhận excel", lambda r: "spreadsheet" in r["covered_skills"]),
            ("nhận sql", lambda r: "sql" in r["covered_skills"]),
            ("coverage > 0", lambda r: r["coverage_ratio"] > 0),
        ],
    },
    {
        "tool": "skill_gap",
        "name": "lấy tín hiệu từ learner_profile",
        "kwargs": {"target_role": "", "learner_profile": {
            "target_role": "nghiên cứu", "programming_background": "Python thành thạo",
            "math_background": "đại số tuyến tính tốt", "current_level": "beginner",
        }},
        "checks": [
            ("khớp ai_researcher", lambda r: r["role_id"] == "ai_researcher"),
            ("nhận python", lambda r: "python" in r["covered_skills"]),
            ("nhận linear_algebra", lambda r: "linear_algebra" in r["covered_skills"]),
        ],
    },
    {
        "tool": "skill_gap",
        "name": "vai trò lạ -> UnknownRole + available_roles, không tự chọn thay user",
        "kwargs": {"target_role": "phi hành gia", "current_skills": ["python"]},
        "checks": [
            ("error UnknownRole", lambda r: r["error"] == "UnknownRole"),
            ("có available_roles", lambda r: len(r["available_roles"]) == 5),
            ("missing_skills rỗng", lambda r: r["missing_skills"] == []),
        ],
    },
    {
        "tool": "skill_gap",
        "name": "current_level advanced -> suy ra kỹ năng nền, có ghi note",
        "kwargs": {"target_role": "mlops", "learner_profile": {"current_level": "advanced"}},
        "checks": [
            ("khớp mlops_engineer", lambda r: r["role_id"] == "mlops_engineer"),
            ("suy ra python", lambda r: "python" in r["covered_skills"]),
            ("ghi note về suy luận", lambda r: len(r["notes"]) > 0),
        ],
    },
]


def run(only: str | None, verbose: bool) -> int:
    cases = [case for case in CASES if not only or case["tool"] == only]
    if not cases:
        print(f"Không có case nào cho tool {only!r}. Tool có sẵn: "
              f"{', '.join(sorted({case['tool'] for case in CASES}))}")
        return 2

    failed = 0
    current_tool = None
    for case in cases:
        tool_name = case["tool"]
        if tool_name != current_tool:
            current_tool = tool_name
            registered = "OK" if tool_name in TOOL_FUNCTIONS else "MISSING trong TOOL_FUNCTIONS"
            print(f"\n=== {tool_name} (registry: {registered}) ===")
            if tool_name not in TOOL_FUNCTIONS:
                failed += 1
                continue

        func = TOOL_FUNCTIONS[tool_name]
        try:
            result = func(**case["kwargs"])
        except Exception as exc:  # tool không được phép raise ra ngoài
            print(f"  FAIL  {case['name']}\n        RAISED {type(exc).__name__}: {exc}")
            failed += 1
            continue

        if not isinstance(result, dict):
            print(f"  FAIL  {case['name']}\n        kết quả không phải dict: {type(result).__name__}")
            failed += 1
            continue

        broken: list[str] = []
        for label, check in case["checks"]:
            try:
                if not check(result):
                    broken.append(label)
            except Exception as exc:
                broken.append(f"{label} (lỗi khi kiểm tra: {type(exc).__name__})")

        if broken:
            failed += 1
            print(f"  FAIL  {case['name']}")
            for label in broken:
                print(f"        - {label}")
            print(f"        got: {_summary(result)}")
        else:
            print(f"  PASS  {case['name']}")
            if verbose:
                print(f"        {_summary(result)}")

    total = len(cases)
    print(f"\n{total - failed}/{total} PASS")
    if failed:
        print("QUICKTEST FAILED")
    else:
        print("QUICKTEST PASSED — tool mới sẵn sàng cho eval và demo.")
    return 1 if failed else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Quicktest các tool mới của nhóm (deterministic, không cần API key).")
    parser.add_argument("--only", default=None, help="Chỉ chạy một tool: profile_gate | courses | plan_weekly | skill_gap")
    parser.add_argument("--verbose", action="store_true", help="In summary output của case PASS")
    args = parser.parse_args()
    raise SystemExit(run(args.only, args.verbose))


if __name__ == "__main__":
    main()
