from __future__ import annotations

import unittest

from scripts.gaokao_core import (
    allocate_counts,
    build_recommendations,
    classify_risk,
    detect_conflicts,
    normalize_records,
    rank_is_better,
)


class GaokaoCoreTest(unittest.TestCase):
    def profile(self) -> dict:
        return {
            "exam": {"rank": 80000},
            "preferences": {"rejected_majors": ["生物工程"]},
            "constraints": {
                "tuition_budget_per_year": 18000,
                "accept_high_tuition_programs": False,
                "accept_sino_foreign_programs": False,
                "accept_joint_training": False,
                "accept_remote_campus": False,
                "physical_exam_restrictions": ["体检限制示例"],
                "color_vision_status": "体检状态示例",
            },
        }

    def record(self, ranks: list[int], data_level: str = "major", confidence: str = "A") -> dict:
        return {
            "university": "测试大学",
            "group": "物理类 01 专业组",
            "major": "示例专业A",
            "admission_type": "普通类",
            "tuition": 12000,
            "risk_flags": {},
            "group_majors": [{"name": "示例专业A", "status": "preferred", "tuition": 12000, "physical_exam": []}],
            "history": [
                {"year": 2023 + index, "rank": rank, "data_level": data_level, "confidence": confidence}
                for index, rank in enumerate(ranks)
            ],
        }

    def test_smaller_rank_is_better(self) -> None:
        self.assertTrue(rank_is_better(10000, 20000))
        self.assertFalse(rank_is_better(30000, 20000))

    def test_risk_uses_rank_direction(self) -> None:
        normalized = normalize_records([self.record([90000, 88000, 86000])])[0]
        level, warnings = classify_risk(80000, normalized)
        self.assertIn(level, {"保", "强保"})
        self.assertEqual([], [item for item in warnings if "位次" in item and "错误" in item])

    def test_group_line_cannot_replace_major_line(self) -> None:
        normalized = normalize_records([self.record([90000, 88000, 86000], data_level="group")])[0]
        _level, warnings = classify_risk(80000, normalized)
        self.assertTrue(any("不能用学校或专业组最低线代替专业线" in item for item in warnings))

    def test_constraints_block_unacceptable_record(self) -> None:
        record = self.record([100000, 98000, 96000])
        record["tuition"] = 32000
        record["risk_flags"] = {"sino_foreign": True, "high_tuition": True, "remote_campus": True}
        record["group_majors"] = [{"name": "示例受限专业", "status": "rejected", "tuition": 32000, "physical_exam": ["体检限制示例"]}]
        recommendations = build_recommendations(self.profile(), [record])
        self.assertEqual("不可报", recommendations[0]["risk_level"])
        self.assertTrue(any("用户不接受中外合作" in item for item in recommendations[0]["warnings"]))

    def test_low_confidence_downgrades_and_conflict_detects(self) -> None:
        record = self.record([90000], data_level="group", confidence="C")
        record["history"].append({"year": 2023, "rank": 95000, "data_level": "major", "confidence": "C"})
        conflicts = detect_conflicts([record])
        conflict_types = {item["type"] for item in conflicts}
        self.assertIn("rank_conflict", conflict_types)
        self.assertIn("mixed_data_level", conflict_types)
        self.assertIn("low_confidence", conflict_types)

    def test_custom_risk_ratio_changes_allocation(self) -> None:
        default_counts = allocate_counts(20, {"reach": 0.15, "target": 0.55, "safety": 0.30})
        conservative_counts = allocate_counts(20, {"reach": 0.10, "target": 0.45, "safety": 0.45})
        self.assertEqual({"reach": 3, "target": 11, "safety": 6}, default_counts)
        self.assertEqual({"reach": 2, "target": 9, "safety": 9}, conservative_counts)


if __name__ == "__main__":
    unittest.main()
