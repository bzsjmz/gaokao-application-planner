from __future__ import annotations

import argparse
import json

from gaokao_core import detect_conflicts, ensure_records, read_json


def main() -> int:
    parser = argparse.ArgumentParser(description="检测录取数据冲突和可信度问题")
    parser.add_argument("--records", required=True, help="录取记录 JSON")
    args = parser.parse_args()

    records = ensure_records(read_json(args.records))
    conflicts = detect_conflicts(records)
    print(json.dumps(conflicts, ensure_ascii=False, indent=2))
    return 1 if any(item["type"] == "rank_conflict" for item in conflicts) else 0


if __name__ == "__main__":
    raise SystemExit(main())

