from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import median
from typing import Any, Iterable


CONFIDENCE_ORDER = {"A": 4, "B": 3, "C": 2, "D": 1}
DATA_LEVEL_ORDER = {"major": 3, "group": 2, "university": 1}


class GaokaoError(ValueError):
    """Raised when input data is not usable for deterministic analysis."""


def read_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: str | Path, data: Any) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def parse_scalar(value: str) -> Any:
    raw = value.strip()
    if raw in {"null", "None", "~", ""}:
        return None
    if raw in {"true", "True"}:
        return True
    if raw in {"false", "False"}:
        return False
    if raw.startswith("[") and raw.endswith("]"):
        inside = raw[1:-1].strip()
        if not inside:
            return []
        return [parse_scalar(item.strip()) for item in inside.split(",")]
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw.strip("'\"")


def read_simple_yaml(path: str | Path) -> dict[str, Any]:
    """Read the small YAML subset used by this repository's config files."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]

    for line_number, original in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not original.strip() or original.lstrip().startswith("#"):
            continue
        indent = len(original) - len(original.lstrip(" "))
        text = original.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if text.startswith("- "):
            if not isinstance(parent, list):
                raise GaokaoError(f"YAML 第 {line_number} 行列表位置不合法: {original}")
            parent.append(parse_scalar(text[2:]))
            continue
        if ":" not in text:
            raise GaokaoError(f"YAML 第 {line_number} 行缺少冒号: {original}")
        key, raw_value = text.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if raw_value:
            value = parse_scalar(raw_value)
        else:
            value = {}
        if isinstance(parent, dict):
            parent[key] = value
        else:
            raise GaokaoError(f"YAML 第 {line_number} 行不能在列表下创建映射: {original}")
        if raw_value == "":
            stack.append((indent, value))
    return root


def ensure_records(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, list):
        raise GaokaoError("录取数据必须是 JSON 数组。")
    for index, record in enumerate(data):
        if not isinstance(record, dict):
            raise GaokaoError(f"第 {index + 1} 条记录不是对象。")
    return data


def normalize_rank(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise GaokaoError("位次不能是布尔值。")
    try:
        rank = int(str(value).replace(",", "").strip())
    except ValueError as exc:
        raise GaokaoError(f"无法解析位次: {value!r}") from exc
    if rank <= 0:
        raise GaokaoError(f"位次必须是正整数: {value!r}")
    return rank


def rank_is_better(rank_a: int, rank_b: int) -> bool:
    """Return True when rank_a is a stronger rank than rank_b."""
    return rank_a < rank_b


def normalize_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for record in records:
        item = dict(record)
        history = []
        for entry in record.get("history", []):
            row = dict(entry)
            row["rank"] = normalize_rank(row.get("rank"))
            history.append(row)
        history.sort(key=lambda row: row.get("year") or 0)
        item["history"] = history
        item["rank_stats"] = rank_stats(history)
        normalized.append(item)
    return normalized


def rank_stats(history: Iterable[dict[str, Any]]) -> dict[str, Any]:
    ranks = [entry["rank"] for entry in history if entry.get("rank") is not None]
    if not ranks:
        return {"count": 0}
    return {
        "count": len(ranks),
        "best_rank": min(ranks),
        "worst_rank": max(ranks),
        "median_rank": int(median(ranks)),
        "average_rank": int(sum(ranks) / len(ranks)),
        "span": max(ranks) - min(ranks),
    }


def confidence_for_record(record: dict[str, Any]) -> str:
    levels = [entry.get("confidence", "D") for entry in record.get("history", [])]
    if not levels:
        return "D"
    return min(levels, key=lambda level: CONFIDENCE_ORDER.get(level, 0))


def best_data_level(record: dict[str, Any]) -> str | None:
    levels = [entry.get("data_level") for entry in record.get("history", []) if entry.get("data_level")]
    if not levels:
        return None
    return max(levels, key=lambda level: DATA_LEVEL_ORDER.get(level, 0))


def history_years(record: dict[str, Any]) -> list[int]:
    return [entry["year"] for entry in record.get("history", []) if isinstance(entry.get("year"), int)]


def evaluate_adjustment_risk(record: dict[str, Any], profile: dict[str, Any]) -> tuple[str, list[str]]:
    warnings: list[str] = []
    constraints = profile.get("constraints", {})
    preferences = profile.get("preferences", {})
    rejected = set(preferences.get("rejected_majors") or [])
    budget = constraints.get("tuition_budget_per_year")
    accept_high = constraints.get("accept_high_tuition_programs")
    accept_sino = constraints.get("accept_sino_foreign_programs")
    accept_joint = constraints.get("accept_joint_training")
    accept_remote = constraints.get("accept_remote_campus")
    physical = set(constraints.get("physical_exam_restrictions") or [])
    color_status = constraints.get("color_vision_status")
    flags = record.get("risk_flags") or {}

    if budget is not None and record.get("tuition") is not None and record["tuition"] > budget:
        warnings.append("学费超过预算")
    if flags.get("high_tuition") and accept_high is False:
        warnings.append("用户不接受高收费项目")
    if flags.get("sino_foreign") and accept_sino is False:
        warnings.append("用户不接受中外合作")
    if flags.get("joint_training") and accept_joint is False:
        warnings.append("用户不接受联合培养")
    if flags.get("remote_campus") and accept_remote is False:
        warnings.append("用户不接受异地校区")

    for major in record.get("group_majors") or []:
        name = major.get("name")
        if name in rejected or major.get("status") == "rejected":
            warnings.append(f"组内包含不接受专业：{name}")
        major_exam = set(major.get("physical_exam") or [])
        if physical.intersection(major_exam):
            warnings.append(f"组内专业可能受体检限制：{name}")
        if color_status and any("色弱" in str(item) for item in major_exam):
            warnings.append(f"组内专业可能受色弱影响：{name}")
        if budget is not None and major.get("tuition") is not None and major["tuition"] > budget:
            warnings.append(f"组内专业学费超预算：{name}")

    unique = sorted(set(warnings))
    if not unique:
        return "干净组", []
    if any("不接受" in item or "体检" in item for item in unique):
        return "高调剂风险组", unique
    return "基本可接受组", unique


def classify_risk(user_rank: int | None, record: dict[str, Any]) -> tuple[str, list[str]]:
    warnings: list[str] = []
    if user_rank is None:
        return "信息不足", ["缺少用户位次，无法进行位次驱动判断"]
    stats = record.get("rank_stats") or rank_stats(record.get("history", []))
    count = stats.get("count", 0)
    if count < 3:
        warnings.append(f"仅找到 {count} 年有效位次数据，结论可靠性较低")
    data_level = best_data_level(record)
    if data_level != "major":
        warnings.append("缺少具体专业位次，不能用学校或专业组最低线代替专业线")
    confidence = confidence_for_record(record)
    if confidence in {"C", "D"}:
        warnings.append(f"数据可信度为 {confidence}，不宜给出精确结论")
    if count == 0:
        return "信息不足", warnings or ["缺少历史位次"]

    median_rank = stats["median_rank"]
    worst_rank = stats["worst_rank"]
    span = stats.get("span", 0)
    volatility_ratio = span / max(median_rank, 1)
    margin_to_median = median_rank - user_rank
    margin_to_worst = worst_rank - user_rank

    if margin_to_worst > max(12000, median_rank * 0.12) and volatility_ratio < 0.18:
        level = "强保"
    elif margin_to_worst > max(5000, median_rank * 0.05):
        level = "保"
    elif margin_to_median >= -max(3000, median_rank * 0.03):
        level = "稳"
    else:
        level = "冲"

    if count < 3 or confidence in {"C", "D"}:
        if level == "强保":
            level = "保"
        elif level == "保":
            level = "稳"
    return level, warnings


def score_record(level: str, adjustment_risk: str, confidence: str, warnings: list[str]) -> int:
    base = {"强保": 92, "保": 82, "稳": 72, "冲": 55, "信息不足": 35, "不可报": 0}.get(level, 30)
    if adjustment_risk == "高调剂风险组":
        base -= 18
    elif adjustment_risk == "基本可接受组":
        base -= 6
    base += {"A": 8, "B": 4, "C": -8, "D": -15}.get(confidence, -10)
    base -= min(20, len(warnings) * 3)
    return max(0, min(100, base))


def allocate_counts(total: int, risk_ratio: dict[str, float] | None = None) -> dict[str, int]:
    """Allocate a target volunteer count by reach/target/safety ratio."""
    if total < 0:
        raise GaokaoError("志愿数量不能为负数。")
    ratio = risk_ratio or {"reach": 0.15, "target": 0.55, "safety": 0.30}
    keys = ["reach", "target", "safety"]
    values = [float(ratio.get(key, 0)) for key in keys]
    ratio_sum = sum(values)
    if ratio_sum <= 0:
        raise GaokaoError("冲稳保比例之和必须大于 0。")
    exact = {key: total * value / ratio_sum for key, value in zip(keys, values)}
    counts = {key: math.floor(value) for key, value in exact.items()}
    remaining = total - sum(counts.values())
    order = sorted(keys, key=lambda key: exact[key] - counts[key], reverse=True)
    for key in order[:remaining]:
        counts[key] += 1
    return counts


def build_recommendations(profile: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    user_rank = normalize_rank(profile.get("exam", {}).get("rank"))
    normalized = normalize_records(records)
    recommendations: list[dict[str, Any]] = []
    for record in normalized:
        adjustment_risk, adjustment_warnings = evaluate_adjustment_risk(record, profile)
        level, risk_warnings = classify_risk(user_rank, record)
        warnings = sorted(set(adjustment_warnings + risk_warnings))
        if any("用户不接受" in item or "学费超过预算" in item for item in warnings):
            hard_blocked = True
        else:
            hard_blocked = False
        if hard_blocked:
            level = "不可报"
        confidence = confidence_for_record(record)
        score = score_record(level, adjustment_risk, confidence, warnings)
        recommendations.append(
            {
                "risk_level": level,
                "university": record.get("university"),
                "group": record.get("group"),
                "major": record.get("major"),
                "city": record.get("city"),
                "history_ranks": [
                    {"year": item.get("year"), "rank": item.get("rank"), "data_level": item.get("data_level")}
                    for item in record.get("history", [])
                ],
                "rank_stats": record.get("rank_stats"),
                "user_rank": user_rank,
                "adjustment_risk": adjustment_risk,
                "data_confidence": confidence,
                "score": score,
                "warnings": warnings,
                "conclusion": conclusion_text(level, adjustment_risk, warnings),
            }
        )
    recommendations.sort(key=lambda item: (item["risk_level"] == "不可报", -item["score"], item["university"] or ""))
    for index, item in enumerate(recommendations, 1):
        item["order"] = index
    return recommendations


def conclusion_text(level: str, adjustment_risk: str, warnings: list[str]) -> str:
    if level == "不可报":
        return "存在硬约束不匹配，当前不建议填报。"
    if level == "信息不足":
        return "关键信息不足，只能作为待核验候选。"
    risk_note = "调剂风险较低" if adjustment_risk == "干净组" else f"需注意{adjustment_risk}"
    warning_note = f"；另有 {len(warnings)} 项待核验" if warnings else ""
    return f"可按{level}档考虑，{risk_note}{warning_note}。"


def detect_conflicts(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    for record in normalize_records(records):
        by_year: dict[int, list[dict[str, Any]]] = {}
        levels = set()
        for entry in record.get("history", []):
            if entry.get("year") is not None:
                by_year.setdefault(entry["year"], []).append(entry)
            if entry.get("data_level"):
                levels.add(entry["data_level"])
        for year, entries in by_year.items():
            ranks = {entry.get("rank") for entry in entries if entry.get("rank") is not None}
            if len(ranks) > 1:
                conflicts.append(
                    {
                        "type": "rank_conflict",
                        "university": record.get("university"),
                        "group": record.get("group"),
                        "major": record.get("major"),
                        "year": year,
                        "ranks": sorted(ranks),
                        "message": "同一年同一候选项存在多个位次，需核验来源。",
                    }
                )
        if len(levels) > 1:
            conflicts.append(
                {
                    "type": "mixed_data_level",
                    "university": record.get("university"),
                    "group": record.get("group"),
                    "major": record.get("major"),
                    "levels": sorted(levels),
                    "message": "同一候选项混用了院校/专业组/专业层级数据，分析时需降级。",
                }
            )
        if confidence_for_record(record) in {"C", "D"}:
            conflicts.append(
                {
                    "type": "low_confidence",
                    "university": record.get("university"),
                    "group": record.get("group"),
                    "major": record.get("major"),
                    "confidence": confidence_for_record(record),
                    "message": "数据可信度不足，不能给出精确风险判断。",
                }
            )
    return conflicts


def validate_records(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    required = ["university", "group", "major", "admission_type", "history"]
    for index, record in enumerate(records):
        prefix = f"第 {index + 1} 条"
        for field in required:
            if field not in record:
                errors.append(f"{prefix} 缺少字段: {field}")
        history = record.get("history")
        if not isinstance(history, list) or not history:
            errors.append(f"{prefix} history 必须是非空数组")
            continue
        for row_index, entry in enumerate(history):
            row_prefix = f"{prefix} history[{row_index}]"
            for field in ["year", "rank", "data_level", "confidence"]:
                if field not in entry:
                    errors.append(f"{row_prefix} 缺少字段: {field}")
            if entry.get("data_level") not in {"university", "group", "major"}:
                errors.append(f"{row_prefix} data_level 必须是 university/group/major")
            if entry.get("confidence") not in {"A", "B", "C", "D"}:
                errors.append(f"{row_prefix} confidence 必须是 A/B/C/D")
            try:
                normalize_rank(entry.get("rank"))
            except GaokaoError as exc:
                errors.append(f"{row_prefix} {exc}")
    return errors


def format_history_ranks(history: list[dict[str, Any]]) -> str:
    parts = []
    for item in history:
        rank = item.get("rank")
        if rank is None:
            continue
        parts.append(f"{item.get('year')}：{rank}")
    return "；".join(parts) if parts else "缺失"


def recommendation_table(recommendations: list[dict[str, Any]]) -> str:
    header = "| 顺序 | 风险等级 | 院校 | 专业组 | 目标专业 | 三年位次 | 用户位次 | 调剂风险 | 数据可信度 | 推荐结论 |\n|---:|---|---|---|---|---|---:|---|---|---|"
    rows = []
    for item in recommendations:
        rows.append(
            "| {order} | {risk_level} | {university} | {group} | {major} | {history} | {user_rank} | {adjustment_risk} | {data_confidence} | {conclusion} |".format(
                order=item.get("order"),
                risk_level=item.get("risk_level"),
                university=item.get("university") or "",
                group=item.get("group") or "",
                major=item.get("major") or "",
                history=format_history_ranks(item.get("history_ranks", [])),
                user_rank=item.get("user_rank") or "",
                adjustment_risk=item.get("adjustment_risk") or "",
                data_confidence=item.get("data_confidence") or "",
                conclusion=item.get("conclusion") or "",
            )
        )
    return "\n".join([header] + rows)


def render_report(profile: dict[str, Any], recommendations: list[dict[str, Any]], conflicts: list[dict[str, Any]]) -> str:
    exam = profile.get("exam", {})
    constraints = profile.get("constraints", {})
    preferences = profile.get("preferences", {})
    summary = [
        f"- 省份：{exam.get('province') or '未填写'}",
        f"- 年份：{exam.get('year') or '未填写'}",
        f"- 选科/科类：{exam.get('subject_type') or '未填写'} / {', '.join(exam.get('selected_subjects') or []) or '未填写'}",
        f"- 分数/位次：{exam.get('score') or '未填写'} / {exam.get('rank') or '未填写'}",
        f"- 专业偏好：{', '.join(preferences.get('preferred_majors') or []) or '未填写'}",
        f"- 学费预算：{constraints.get('tuition_budget_per_year') or '未填写'}",
        f"- 体检限制：{', '.join(constraints.get('physical_exam_restrictions') or []) or constraints.get('color_vision_status') or '未填写'}",
    ]
    grouped = []
    for level in ["冲", "稳", "保", "强保", "不可报", "信息不足"]:
        items = [item for item in recommendations if item["risk_level"] == level]
        if items:
            grouped.append(f"### {level}\n" + "\n".join(f"- {item['university']} {item.get('group') or ''} {item.get('major') or ''}：{item['conclusion']}" for item in items))
    verification = [f"- {item['message']}（{item.get('university', '')} {item.get('major', '')}）" for item in conflicts]
    for item in recommendations:
        for warning in item.get("warnings", []):
            verification.append(f"- {item['university']} {item.get('major') or ''}：{warning}")
    final_order = [
        f"{item['order']}. {item['risk_level']} - {item['university']} - {item.get('group') or ''} - {item.get('major') or ''}"
        for item in recommendations
        if item["risk_level"] != "不可报"
    ]
    return "\n\n".join(
        [
            "# 高考志愿冲稳保候选报告",
            "## 考生信息摘要\n" + "\n".join(summary),
            "## 数据说明\n本报告基于本地录取记录生成。若来源缺失、冲突或可信度为 C/D，应在正式填报前补查官方数据。",
            "## 推荐总表\n" + recommendation_table(recommendations),
            "## 分组结果\n" + ("\n\n".join(grouped) if grouped else "暂无可分组候选。"),
            "## 风险与待核验事项\n" + ("\n".join(sorted(set(verification))) if verification else "- 暂无脚本检测到的风险。"),
            "## 最终排序建议\n" + ("\n".join(final_order) if final_order else "暂无可直接排序的候选。"),
            "> 该排序是基于当前公开数据的辅助方案，最终应以本省教育考试院发布的当年招生计划、专业组代码、招生章程和正式填报系统为准。",
        ]
    ) + "\n"


def add_common_record_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--records", "--input", dest="records", required=True, help="录取记录 JSON 文件")
