from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from design_assistant.checks import check_record
from design_assistant.records import create_project
from fixtures import complete_new


class RecordCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / "记录"
        create_project(self.project, "周报", "每周五做周报，数据不出内网。")
        self.draft = json.loads((self.project / "record.json").read_text(encoding="utf-8"))
        self.ready = complete_new(deepcopy(self.draft))

    def test_draft_cannot_pass_as_complete_design(self):
        self.assertTrue(check_record(self.draft))

    def test_complete_design_passes_structural_check(self):
        self.assertEqual(check_record(self.ready), [])

    def test_recommendation_cannot_violate_or_omit_a_hard_constraint(self):
        for status in ["unmet", "unknown", None]:
            record = deepcopy(self.ready)
            if status is None:
                record["options"][0]["constraint_checks"] = []
            else:
                record["options"][0]["constraint_checks"][0]["status"] = status
            with self.subTest(status=status):
                errors = check_record(record)
                self.assertTrue(errors)
                self.assertTrue(any("L1" in error for error in errors))

    def test_unknown_or_duplicate_evidence_ids_are_rejected(self):
        record = deepcopy(self.ready)
        record["options"][0]["claims"] = ["C999"]
        self.assertTrue(any("C999" in error for error in check_record(record)))
        record = deepcopy(self.ready)
        record["claims"].append(deepcopy(record["claims"][0]))
        self.assertTrue(any("C1" in error for error in check_record(record)))

    def test_tasks_need_completion_criteria_and_acyclic_known_dependencies(self):
        for mutate in ["missing_completion", "cycle", "unknown"]:
            record = deepcopy(self.ready)
            if mutate == "missing_completion":
                record["tasks"][0]["done_when"] = " "
            elif mutate == "cycle":
                record["tasks"][0]["depends_on"] = ["T2"]
                record["tasks"].append({"id": "T2", "title": "下游", "done_when": "已交付", "depends_on": ["T1"]})
            else:
                record["tasks"][0]["depends_on"] = ["T99"]
            with self.subTest(mutate=mutate):
                self.assertTrue(check_record(record))

    def test_audit_requires_evidence_linked_analysis_but_not_a_rebuild_design(self):
        record = deepcopy(self.draft)
        record["kind"] = "audit"
        record["state"] = "recommended"
        record["goal"] = "了解现有项目"
        record["boundaries"] = "仅根据描述分析，不运行项目。"
        record["analysis"] = {
            "composition": "入口 main.py，读取本地文件。依据 C1。",
            "purpose": "用户描述为汇总工具，未运行核查。",
            "scenarios": "按周汇总。",
            "coverage": "只依据用户描述，未提供源码。",
            "findings": [],
        }
        self.assertEqual(check_record(record), [])
        record["analysis"]["findings"].append({"text": "发现风险", "claims": ["C99"], "suggestion": "核查输入来源"})
        self.assertTrue(any("C99" in error for error in check_record(record)))

    def test_malformed_record_returns_errors_instead_of_crashing(self):
        for record in [None, [], {}, {"schema_version": 99}, {**self.ready, "claims": "wrong"}, {**self.ready, "options": [None]}]:
            with self.subTest(record=type(record).__name__):
                self.assertTrue(check_record(record))

    def test_complete_conditional_design_does_not_need_a_forced_recommendation(self):
        record = deepcopy(self.ready)
        record["state"] = "conditional"
        record["recommendation"] = None
        record["options"][0]["condition"] = "如果现有内网工具支持周区间汇总。"
        self.assertEqual(check_record(record), [])
        record["options"][0]["condition"] = " "
        self.assertTrue(check_record(record))

    def test_conditional_branch_still_has_to_satisfy_every_hard_constraint(self):
        record = deepcopy(self.ready)
        record["state"] = "conditional"
        record["recommendation"] = None
        record["options"][0]["condition"] = "如果内网处理能力存在。"
        record["options"][0]["constraint_checks"][0]["status"] = "unknown"
        self.assertTrue(any("L1" in error for error in check_record(record)))


if __name__ == "__main__":
    unittest.main()
