from __future__ import annotations

import argparse

from gaokao_core import ensure_records, normalize_records, read_json, write_json


def main() -> int:
    parser = argparse.ArgumentParser(description="规范化录取位次数据")
    parser.add_argument("--input", required=True, help="输入 JSON 文件")
    parser.add_argument("--output", required=True, help="输出 JSON 文件")
    args = parser.parse_args()

    records = ensure_records(read_json(args.input))
    normalized = normalize_records(records)
    write_json(args.output, normalized)
    print(f"已输出规范化数据: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

