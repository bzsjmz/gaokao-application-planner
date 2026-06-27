from __future__ import annotations

import argparse
from pathlib import Path

from gaokao_core import build_recommendations, detect_conflicts, ensure_records, read_json, read_simple_yaml, render_report


def main() -> int:
    parser = argparse.ArgumentParser(description="生成高考志愿冲稳保 Markdown 报告")
    parser.add_argument("--profile", required=True, help="考生档案 YAML")
    parser.add_argument("--records", required=True, help="录取记录 JSON")
    parser.add_argument("--template", required=False, help="保留参数：报告模板路径")
    parser.add_argument("--output", required=True, help="输出 Markdown 路径")
    args = parser.parse_args()

    profile = read_simple_yaml(args.profile)
    records = ensure_records(read_json(args.records))
    recommendations = build_recommendations(profile, records)
    conflicts = detect_conflicts(records)
    report = render_report(profile, recommendations, conflicts)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(f"已生成报告: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

