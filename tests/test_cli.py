import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from design_assistant.records import create_project, save_revision
from fixtures import complete_new


ROOT = Path(__file__).resolve().parents[1]


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "本地 设计"

    def command(self, *args):
        return subprocess.run([sys.executable, "-m", "design_assistant", *map(str, args)],
                              cwd=ROOT, capture_output=True, encoding="utf-8",
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def ready_project(self):
        create_project(self.project, "周报", "每周五周报，数据不出内网。")
        path = self.project / "record.json"
        record = complete_new(json.loads(path.read_text(encoding="utf-8")))
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        save_revision(self.project, "完成设计草案")

    def test_new_to_revise_check_and_pack_is_runnable(self):
        brief_file = self.root / "需求.txt"
        brief_file.write_text("每周五做周报，数据不出内网。", encoding="utf-8")
        result = self.command("new", "--title", "周报", "--brief-file", brief_file, "--output", self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.command("check", self.project).returncode, 1)
        path = self.project / "record.json"
        record = complete_new(json.loads(path.read_text(encoding="utf-8")))
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.command("revise", self.project, "--reason", "形成方案").returncode, 0)
        result = self.command("check", self.project, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])
        (self.project / ".env").write_text("API_KEY=never-export", encoding="utf-8")
        output = self.root / "设计 包.zip"
        result = self.command("pack", self.project, "--output", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(output) as archive:
            names = archive.namelist()
            self.assertIn("record.json", names)
            self.assertIn("design.md", names)
            self.assertIn("versions/0001/record.json", names)
            self.assertIn("versions/0002/record.json", names)
            self.assertNotIn(".env", names)
            manifest = json.loads(archive.read("manifest.json"))
            for name, digest in manifest["sha256"].items():
                self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), digest)

    def test_pack_refuses_unrecorded_edits_and_never_overwrites_output(self):
        self.ready_project()
        output = self.root / "pack.zip"
        output.write_bytes(b"existing")
        self.assertNotEqual(self.command("pack", self.project, "--output", output).returncode, 0)
        self.assertEqual(output.read_bytes(), b"existing")
        path = self.project / "record.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["title"] = "尚未记录的改动"
        path.write_text(json.dumps(record), encoding="utf-8")
        destination = self.root / "new.zip"
        result = self.command("pack", self.project, "--output", destination)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(destination.exists())

    def test_audit_analyzes_selected_directory_without_executing_its_code(self):
        source = self.root / "源项目"
        source.mkdir()
        marker = self.root / "SHOULD_NOT_EXIST"
        (source / "main.py").write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n", encoding="utf-8")
        result = self.command("audit", source, "--output", self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())
        record = json.loads((self.project / "record.json").read_text(encoding="utf-8"))
        record.update(goal="理解项目", boundaries="仅静态分析")
        record["state"] = "recommended"
        record["analysis"].update(composition="main.py 一个入口。", purpose="未获业务确认。",
                                  scenarios="从入口看文件写入行为，不能推出实际用途。", coverage="只读入口源码，未执行。")
        (self.project / "record.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.command("revise", self.project, "--reason", "记录静态核查").returncode, 0)
        output = self.root / "audit.zip"
        self.assertEqual(self.command("pack", self.project, "--output", output).returncode, 0)
        with zipfile.ZipFile(output) as archive:
            self.assertIn("sources.md", archive.namelist())
            self.assertNotIn("main.py", archive.namelist())

    def test_malformed_json_reports_a_cli_error_without_traceback(self):
        self.ready_project()
        (self.project / "record.json").write_text("{bad", encoding="utf-8")
        result = self.command("check", self.project)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_export_rejects_a_linked_document(self):
        self.ready_project()
        external = self.root / "external.md"
        external.write_text("external-private", encoding="utf-8")
        document = self.project / "design.md"
        original = document.read_bytes()
        document.unlink()
        try:
            document.symlink_to(external)
        except OSError:
            document.write_bytes(original)
            self.skipTest("此 Windows 环境不允许创建文件符号链接。")
        output = self.root / "linked.zip"
        self.assertNotEqual(self.command("pack", self.project, "--output", output).returncode, 0)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
