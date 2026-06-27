from __future__ import annotations

import argparse

from gaokao_core import build_recommendations, ensure_records, read_json, read_simple_yaml, recommendation_table


def main() -> int:
    parser = argparse.ArgumentParser(description="根据考生档案和录取记录计算冲稳保风险等级")
    parser.add_argument("--profile", required=True, help="考生档案 YAML")
    parser.add_argument("--records", required=True, help="录取记录 JSON")
    args = parser.parse_args()

    profile = read_simple_yaml(args.profile)
    records = ensure_records(read_json(args.records))
    recommendations = build_recommendations(profile, records)
    print(recommendation_table(recommendations))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

