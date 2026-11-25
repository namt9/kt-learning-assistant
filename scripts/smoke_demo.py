"""Kiểm tra nhanh trước buổi demo: hệ thống đang chạy trả lời đủ các bước.

    python scripts/smoke_demo.py                 # mặc định http://localhost:8000, chế độ hybrid
    python scripts/smoke_demo.py --mode rule     # không gọi LLM (khi mất mạng)

Chỉ dùng thư viện chuẩn. Ghi bài nộp dưới mã sinh viên `sv_smoke` để không lẫn với sinh viên demo.
"""

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "data" / "demo"


def call(base, path, body=None, timeout=300):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def submit(base, mode, file):
    body = {
        "student_id": "sv_smoke",
        "problem_id": "P001",
        "language": "c",
        "source_code": (DEMO / file).read_text(encoding="utf-8"),
        "mode": mode,
    }
    t = time.time()
    r = call(base, "/tutor/submit", body)
    return r, time.time() - t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "rule", "llm_only"])
    args = ap.parse_args(argv)
    ok = True

    print("1. /health:", call(args.base, "/health"))
    print("2. bài tập:", len(call(args.base, "/problems")), "bài")

    r, dt = submit(args.base, args.mode, "p001_ba_loi.c")
    steps = [(s["agent"], s["status"]) for s in r["trace"]]
    bugs = [f["bug_pattern"] for f in r["diagnosis"]["findings"]] if r.get("diagnosis") else []
    print(f"3. nộp bài 3 lỗi ({dt:.0f}s):", r["report"]["grading"]["verdict"], steps)
    print("   lỗi:", bugs, "· LLM:", (r.get("diagnosis") or {}).get("llm_provider"))
    ok &= all(status == "ok" for _, status in steps)

    r, dt = submit(args.base, "rule", "p001_vong_lap_vo_han.c")
    verdict = r["report"]["grading"]["verdict"]
    print(f"4. vòng lặp vô hạn ({dt:.0f}s):", verdict)
    ok &= verdict == "TLE"

    c = call(args.base, "/tutor/chat", {"student_id": "sv_smoke", "message": "Con trỏ là gì?"})
    print("5. chat:", c["agent"], "·", c.get("llm_provider"), "·", len(c["text"]), "ký tự")

    p = call(args.base, "/students/sv_smoke/profile")
    print("6. hồ sơ:", p["submissions"], "lần nộp")

    print("KẾT QUẢ:", "ỔN" if ok else "CÓ BƯỚC LỖI, xem ở trên")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
