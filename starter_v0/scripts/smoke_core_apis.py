"""Smoke test các tool API thật (role B, TOOL-SETUP.md mục 4–9).

Gom các one-liner trong TOOL-SETUP.md thành một lệnh, đọc `.env` trước khi import
registry, gọi implementation thật qua TOOL_FUNCTIONS, và in `error` / `message` /
summary ngắn. Không index thẳng `items[0]` khi response có thể rỗng.

    python scripts/smoke_core_apis.py                     # chỉ core: lookup, fetch, timeline, social_search
    python scripts/smoke_core_apis.py --include-optional  # thêm papers, paper_text, send (dry-run)
    python scripts/smoke_core_apis.py --only lookup

Quy tắc đọc kết quả:
  - Research tool PASS khi `error` là None VÀ có ít nhất một item.
  - Telegram `send` PASS khi `status` là `needs_confirmation` (dry-run, KHÔNG gửi thật).
  - Thiếu env var -> SKIP, không tính là FAIL (nhưng core SKIP thì chưa đủ gate chạy eval).

Script KHÔNG in giá trị API key/token, chỉ in tên biến và trạng thái set/unset.
Smoke test tiêu quota — chỉ chạy tool nhóm thực sự dùng.

Exit code 0 = không có FAIL nào.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

from env_loader import load_lab_env  # noqa: E402

load_lab_env(ROOT)

from tools import TOOL_FUNCTIONS  # noqa: E402


CHECKS: list[dict[str, Any]] = [
    {
        "tool": "lookup",
        "track": "core",
        "provider": "Tavily",
        "requires_env": ["TAVILY_API_KEY"],
        "kwargs": {"query": "machine learning roadmap beginner", "max_results": 1},
    },
    {
        "tool": "fetch",
        "track": "core",
        "provider": "Firecrawl",
        "requires_env": ["FIRECRAWL_API_KEY"],
        "kwargs": {"url": "https://example.com"},
    },
    {
        "tool": "timeline",
        "track": "core",
        "provider": "RapidAPI twitter-api45",
        "requires_env": ["RAPIDAPI_KEY"],
        "kwargs": {"screenname": "karpathy", "limit": 1},
    },
    {
        "tool": "social_search",
        "track": "core",
        "provider": "RapidAPI twitter-api45",
        "requires_env": ["RAPIDAPI_KEY"],
        "kwargs": {"query": "AI roadmap", "limit": 1},
    },
    {
        "tool": "papers",
        "track": "optional",
        "provider": "arXiv",
        "requires_env": [],
        "kwargs": {"query": "AI agent evaluation", "max_results": 1},
    },
    {
        "tool": "paper_text",
        "track": "optional",
        "provider": "arXiv PDF + pypdf",
        "requires_env": [],
        "kwargs": {"arxiv_url": "1706.03762", "max_pages": 1},
        "expect": "chars",
    },
    {
        "tool": "send",
        "track": "optional",
        "provider": "Telegram (dry-run, KHÔNG gửi)",
        "requires_env": ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"],
        "kwargs": {"text": "AI20k dry run", "confirmed": False},
        "expect": "needs_confirmation",
    },
]


def _env_status(names: list[str]) -> tuple[bool, str]:
    if not names:
        return True, "không cần key"
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        return False, f"thiếu {', '.join(missing)}"
    return True, f"{', '.join(names)} = <set>"


def _evaluate(check: dict[str, Any], result: Any) -> tuple[str, str]:
    if not isinstance(result, dict):
        return "FAIL", f"kết quả không phải dict: {type(result).__name__}"

    error = result.get("error")
    message = result.get("message")
    expect = check.get("expect", "items")

    if expect == "needs_confirmation":
        status = result.get("status")
        if status == "needs_confirmation":
            return "PASS", "status=needs_confirmation (confirmation boundary OK, chưa gửi gì)"
        return "FAIL", f"status={status!r} error={error!r} — dry-run phải dừng ở needs_confirmation"

    if error:
        return "FAIL", f"error={error} message={message}"

    if expect == "chars":
        chars = result.get("chars_returned")
        if chars:
            return "PASS", f"chars_returned={chars}"
        return "FAIL", f"chars_returned={chars!r} message={message}"

    items = result.get("items") or []
    if not items:
        return "FAIL", f"item_count=0 message={message}"
    first_title = items[0].get("title") if isinstance(items[0], dict) else None
    return "PASS", f"item_count={len(items)} first_title={first_title!r}"


def run(only: str | None, include_optional: bool) -> int:
    checks = [item for item in CHECKS if include_optional or item["track"] == "core"]
    if only:
        checks = [item for item in CHECKS if item["tool"] == only]
    if not checks:
        print(f"Không có check nào cho tool {only!r}. Có sẵn: {', '.join(item['tool'] for item in CHECKS)}")
        return 2

    passed = failed = skipped = 0
    for check in checks:
        tool_name = check["tool"]
        label = f"[{check['track'].upper()}] {tool_name:<14} ({check['provider']})"

        if tool_name not in TOOL_FUNCTIONS:
            print(f"FAIL {label}\n     tool không có trong TOOL_FUNCTIONS")
            failed += 1
            continue

        env_ok, env_note = _env_status(check["requires_env"])
        if not env_ok:
            print(f"SKIP {label}\n     {env_note} trong .env")
            skipped += 1
            continue

        try:
            result = TOOL_FUNCTIONS[tool_name](**check["kwargs"])
        except Exception as exc:
            # Không in raw exception của Telegram: URL lỗi có thể chứa bot token.
            detail = type(exc).__name__ if tool_name == "send" else f"{type(exc).__name__}: {exc}"
            print(f"FAIL {label}\n     RAISED {detail}")
            failed += 1
            continue

        status, note = _evaluate(check, result)
        print(f"{status} {label}\n     {note}")
        if status == "PASS":
            passed += 1
        else:
            failed += 1

    print(f"\nPASS={passed} FAIL={failed} SKIP={skipped}")
    core_not_passed = [
        item["tool"] for item in checks
        if item["track"] == "core" and not _env_status(item["requires_env"])[0]
    ]
    if core_not_passed:
        print(f"Core tool chưa test được vì thiếu key: {', '.join(core_not_passed)} "
              "— điền .env rồi chạy lại trước khi chạy run_eval.py.")
    if failed:
        print("SMOKE TEST FAILED")
    elif skipped:
        print("Không có FAIL, nhưng còn tool bị SKIP.")
    else:
        print("SMOKE TEST PASSED")
    return 1 if failed else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Smoke test các tool API thật theo TOOL-SETUP.md.")
    parser.add_argument("--only", default=None, help="Chỉ chạy một tool, ví dụ --only lookup")
    parser.add_argument("--include-optional", action="store_true",
                        help="Chạy thêm papers, paper_text, send (dry-run). Mặc định chỉ core.")
    args = parser.parse_args()
    raise SystemExit(run(args.only, args.include_optional))


if __name__ == "__main__":
    main()
