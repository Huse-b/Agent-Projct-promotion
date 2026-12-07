import json
from pathlib import Path
import tempfile
import unittest

from design_assistant.records import create_project, save_revision
from fixtures import complete_new


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "设计"
        create_project(self.project, "日报", "每天下午做日报，数据不出内网。")

    def edit(self, **changes):
        path = self.project / "record.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record.update(changes)
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")

    def test_revision_preserves_original_and_reason_with_field_changes(self):
        initial = (self.project / "versions/0001/record.json").read_bytes()
        self.edit(title="周报", brief="改为每周五周报，内网限制不变。")
        self.assertEqual(save_revision(self.project, "业务变化：日报改周报"), 2)
        current = json.loads((self.project / "record.json").read_text(encoding="utf-8"))
        self.assertEqual(current["revision_reason"], "业务变化：日报改周报")
        self.assertIn("brief", current["changed_fields"])
        self.assertIn("title", current["changed_fields"])
        self.assertEqual((self.project / "versions/0001/record.json").read_bytes(), initial)
        self.assertIn("周报", (self.project / "design.md").read_text(encoding="utf-8"))

    def test_constraint_removal_is_visible_and_previous_constraint_survives(self):
        record = json.loads((self.project / "record.json").read_text(encoding="utf-8"))
        complete_new(record)
        (self.project / "record.json").write_text(json.dumps(record), encoding="utf-8")
        save_revision(self.project, "补齐初稿")
        self.edit(constraints=[])
        save_revision(self.project, "用户修订限制，保留历史")
        previous = json.loads((self.project / "versions/0002/record.json").read_text(encoding="utf-8"))
        latest = json.loads((self.project / "record.json").read_text(encoding="utf-8"))
        self.assertEqual(previous["constraints"][0]["text"], "数据不得离开内网")
        self.assertIn("constraints", latest["changed_fields"])

    def test_blank_reason_or_wrong_version_changes_no_snapshot(self):
        with self.assertRaises(ValueError):
            save_revision(self.project, " ")
        self.edit(revision=500)
        with self.assertRaises(ValueError):
            save_revision(self.project, "尝试")
        self.assertEqual([p.name for p in (self.project / "versions").iterdir()], ["0001"])

    def test_oversized_revision_metadata_keeps_history_intact(self):
        original = (self.project / "record.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "2 MiB"):
            save_revision(self.project, "鲸" * 800000)
        self.assertEqual((self.project / "record.json").read_bytes(), original)
        self.assertEqual([p.name for p in (self.project / "versions").iterdir()], ["0001"])

    def test_modified_source_snapshot_cannot_be_silently_reused(self):
        source = self.root / "source"
        source.mkdir()
        audit = self.root / "audit"
        create_project(audit, "分析", "项目分析", source=source)
        (audit / "sources.md").write_text("invented source", encoding="utf-8")
        with self.assertRaises(ValueError):
            save_revision(audit, "补充分析")
        self.assertFalse((audit / "versions/0002").exists())


if __name__ == "__main__":
    unittest.main()
