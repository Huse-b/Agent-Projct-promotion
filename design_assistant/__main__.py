"""Run with: python -m design_assistant --help."""

import argparse
import json
from pathlib import Path
import sys

from .checks import check_record
from .export import export_pack
from .records import create_project, read_record, save_revision, verify_sources


def _brief_options(parser, required=False):
    group = parser.add_mutually_exclusive_group(required=required)
    group.add_argument("--brief", help="需求原话")
    group.add_argument("--brief-file", type=Path, help="UTF-8 需求文件")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="项目设计助手：本地记录、只读资料地图、修订与设计包。")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="创建新项目设计草稿")
    new.add_argument("--title", required=True)
    _brief_options(new, required=True)
    new.add_argument("--output", type=Path, required=True)
    audit = commands.add_parser("audit", help="创建旧项目分析草稿与只读资料地图")
    audit.add_argument("source", type=Path)
    audit.add_argument("--title")
    _brief_options(audit)
    audit.add_argument("--output", type=Path, required=True)
    revise = commands.add_parser("revise", help="记录改动原因并保存新版本")
    revise.add_argument("project", type=Path)
    revise.add_argument("--reason", required=True)
    check = commands.add_parser("check", help="检查完整性和关联，不判断业务语义")
    check.add_argument("project", type=Path)
    pack = commands.add_parser("pack", help="校验并导出已保存的设计文档及版本")
    pack.add_argument("project", type=Path)
    pack.add_argument("--output", type=Path, required=True)
    for command in (new, audit, revise, check, pack):
        command.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)
    try:
        if args.command in ("new", "audit"):
            brief = args.brief
            if args.brief_file:
                brief = args.brief_file.read_text(encoding="utf-8-sig")
            if args.command == "audit":
                source = args.source
                title = args.title or source.resolve().name
                brief = brief if brief is not None else "只读分析选定项目的构成、目的、用途、问题与改进。"
            else:
                source, title = None, args.title
            path = create_project(args.output, title, brief, source)
            result = {"ok": True, "project": str(path), "status": "draft",
                      "message": "草稿已创建。由宿主模型填写 record.json，形成方案后运行 revise、check、pack。"}
        elif args.command == "revise":
            version = save_revision(args.project, args.reason)
            result = {"ok": True, "revision": version, "message": f"已保存版本 {version}，原版本保留。"}
        elif args.command == "check":
            record = read_record(args.project)
            errors = check_record(record)
            verify_sources(args.project, record)
            result = {"ok": not errors, "errors": errors,
                      "scope": "仅检查结构和关联，未判断方案语义或验证运行效果。"}
        else:
            path = export_pack(args.project, args.output)
            result = {"ok": True, "output": str(path), "message": "设计包已导出，包含原始版本和 SHA256 清单。"}
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "check":
        print("结构检查通过。" if result["ok"] else "记录尚不完整：")
        for error in result["errors"]:
            print(f"- {error}")
        print(result["scope"])
    else:
        print(result["message"])
        if "project" in result:
            print(result["project"])
        if "output" in result:
            print(result["output"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
