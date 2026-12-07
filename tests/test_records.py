import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from design_assistant.records import create_project
from design_assistant.sources import scan_source


class ProjectCreationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_new_keeps_original_brief_and_initial_snapshot(self):
        project = self.root / "项目 空间"
        create_project(project, "周报设计", "每周五生成周报；数据不出内网。")
        record = json.loads((project / "record.json").read_text(encoding="utf-8"))
        self.assertEqual(record["brief"], "每周五生成周报；数据不出内网。")
        self.assertEqual(record["kind"], "new")
        self.assertEqual(record["revision"], 1)
        self.assertEqual(record["claims"][0]["type"], "user")
        self.assertEqual(record["constraints"], [])
        self.assertEqual(record["recommendation"], None)
        self.assertEqual(
            json.loads((project / "versions/0001/record.json").read_text(encoding="utf-8")),
            record,
        )
        self.assertIn("每周五生成周报", (project / "design.md").read_text(encoding="utf-8"))

    def test_existing_directory_is_never_overwritten(self):
        project = self.root / "已有"
        project.mkdir()
        sentinel = project / "record.json"
        sentinel.write_text("user-owned", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            create_project(project, "测试", "需求")
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "user-owned")

    def test_empty_title_or_brief_creates_nothing(self):
        for title, brief in [(" ", "需求"), ("标题", " ")]:
            with self.subTest(title=title):
                target = self.root / "invalid"
                with self.assertRaises(ValueError):
                    create_project(target, title, brief)
                self.assertFalse(target.exists())

    def test_oversized_serialized_record_is_rejected_before_creation(self):
        target = self.root / "too-large"
        # The original brief is also retained as a user claim. Limit the stored
        # UTF-8 record, rather than just the input's character or byte count.
        with self.assertRaisesRegex(ValueError, "2 MiB"):
            create_project(target, "长需求", "鲸" * 400000)
        self.assertFalse(target.exists())

    def test_audit_maps_source_without_modifying_it(self):
        source = self.root / "source"
        source.mkdir()
        readme = source / "README.md"
        readme.write_text("# 工具\n处理订单文件。\n", encoding="utf-8")
        code = source / "main.py"
        code.write_text("print('must not execute')\n", encoding="utf-8")
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir()}
        target = self.root / "分析"
        create_project(target, "订单分析", "了解项目构成", source=source)
        record = json.loads((target / "record.json").read_text(encoding="utf-8"))
        self.assertEqual(record["kind"], "audit")
        self.assertEqual(record["analysis"]["purpose"], "")
        self.assertEqual(record["analysis"]["findings"], [])
        self.assertIn("main.py", (target / "sources.md").read_text(encoding="utf-8"))
        self.assertEqual(
            before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir()}
        )

    def test_audit_output_inside_source_is_rejected(self):
        source = self.root / "source"
        source.mkdir()
        with self.assertRaises(ValueError):
            create_project(source / "report", "分析", "需求", source=source)
        self.assertFalse((source / "report").exists())

    def test_source_map_excludes_credentials_and_directory_links(self):
        source = self.root / "source"
        source.mkdir()
        (source / "README.md").write_text("A description", encoding="utf-8")
        (source / ".env").write_text("API_KEY=do-not-read", encoding="utf-8")
        (source / "credentials.json").write_text('{"token":"secret"}', encoding="utf-8")
        cache = source / "node_modules"
        cache.mkdir()
        (cache / "private.js").write_text("not relevant", encoding="utf-8")
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "secret.py").write_text("outside-private", encoding="utf-8")
        try:
            (source / "linked").symlink_to(outside, target_is_directory=True)
        except OSError:
            pass  # Windows installations may disallow unprivileged symlinks.
        result = scan_source(source)
        self.assertIn("README.md", result)
        self.assertNotIn("do-not-read", result)
        self.assertNotIn("credentials.json", result)
        self.assertNotIn("private.js", result)
        self.assertNotIn("secret.py", result)
        self.assertNotIn("outside-private", result)

    def test_source_map_reports_scan_limit_and_never_loads_oversized_content(self):
        source = self.root / "source"
        source.mkdir()
        (source / "README.md").write_bytes(b"private-large-content" * 30000)
        for i in range(505):
            (source / f"file-{i:03}.py").write_text("x=1", encoding="utf-8")
        result = scan_source(source)
        self.assertIn("500", result)
        self.assertNotIn("private-large-content", result)

    def test_source_map_marks_cap_before_unvisited_sibling_directory(self):
        source = self.root / "source"
        first = source / "a"
        later = source / "b"
        first.mkdir(parents=True)
        later.mkdir()
        for i in range(500):
            (first / f"{i:03}.txt").touch()
        (later / "omitted.txt").touch()
        result = scan_source(source)
        self.assertNotIn("b/omitted.txt", result)
        self.assertIn("达到边界：是", result)


if __name__ == "__main__":
    unittest.main()
