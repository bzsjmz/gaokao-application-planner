from __future__ import annotations

import argparse

from gaokao_core import ensure_records, read_json, validate_records


def main() -> int:
    parser = argparse.ArgumentParser(description="校验录取记录数据")
    parser.add_argument("--schema", required=False, help="保留参数：JSON Schema 路径，当前脚本使用内置关键字段校验")
    parser.add_argument("--input", required=True, help="录取记录 JSON 文件")
    args = parser.parse_args()

    records = ensure_records(read_json(args.input))
    errors = validate_records(records)
    if errors:
        print("校验失败：")
        for error in errors:
            print(f"- {error}")
        return 1
    print("校验通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

