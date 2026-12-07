"""Record creation, document rendering, and immutable-by-convention snapshots."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from .sources import is_link, scan_source


MAX_RECORD_BYTES = 2 * 1024 * 1024


def serialize(record: dict) -> str:
    content = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if len(content.encode("utf-8")) > MAX_RECORD_BYTES:
        raise ValueError("记录文件超过 2 MiB 上限。")
    return content


def render_record(record: dict) -> str:
    lines = [f"# {record['title']}", "", f"类型：{record['kind']}；状态：{record['state']}；版本：{record['revision']}。", "",
             "本文件由本地工具生成；结构检查不等于语义正确、业务确认或实际运行验证。", "",
             "## 需求原话", "", record["brief"], "", "## 背景与目标", "", record["goal"] or "待设计。",
             "", "## 范围与限制", "", record["boundaries"] or "待设计。", ""]
    for limit in record["constraints"]:
        lines.append(f"- **{limit['id']}** {limit['text']}（来源：{', '.join(limit['claims'])}）")
    lines.extend(["", "## 现有能力与依据", ""])
    for claim in record["claims"]:
        lines.extend([
            f"### {claim['id']}: {claim['text']}", "",
            f"类型：{claim['type']}；日期/版本：{claim['date']}；来源：{claim['reference']}",
            f"支持：{claim['supports']}", f"未覆盖：{claim['limits']}", "",
        ])
    if record["kind"] == "audit":
        lines.extend(["## 旧项目分析", ""])
        for key, title in [("composition", "构成"), ("purpose", "目的"), ("scenarios", "用途"), ("coverage", "核查范围与限制")]:
            lines.extend([f"### {title}", "", record["analysis"][key] or "待分析。", ""])
        for finding in record["analysis"]["findings"]:
            lines.extend([f"- {finding['text']}（依据：{', '.join(finding['claims'])}）",
                          f"  改进建议：{finding['suggestion']}"])
    lines.extend(["", "## 方案比较与取舍", ""])
    for option in record["options"]:
        suffix = "（当前推荐）" if option["id"] == record["recommendation"] else ""
        lines.extend([
            f"### {option['id']}: {option['title']}{suffix}", "", option["responsibilities"], "",
            f"取舍：{option['tradeoffs']}", f"依据：{', '.join(option['claims'])}", "",
        ])
        if option.get("condition"):
            lines.extend([f"成立条件：{option['condition']}", ""])
        for check in option["constraint_checks"]:
            lines.append(f"- {check['constraint']}：{check['status']}；{check['explanation']}")
    lines.extend(["", "## 流程图", "", "```mermaid", record["workflow"] or "%% 待设计", "```",
                  "", "## 架构图", "", "```mermaid", record["architecture"] or "%% 待设计", "```",
                  "", "## 实施拆解", ""])
    for task in record["tasks"]:
        lines.extend([f"- **{task['id']} {task['title']}**", f"  完成条件：{task['done_when']}",
                      f"  依赖：{', '.join(task['depends_on']) or '无'}"])
    lines.extend(["", "## 假设与未决项", "", *[f"- 假设：{item}" for item in record["assumptions"]],
                  *[f"- 未决：{item}" for item in record["open_questions"]], "",
                  "## 修订记录", "", f"原因：{record['revision_reason']}",
                  f"变化字段：{', '.join(record.get('changed_fields', [])) or '首次记录'}", ""])
    return "\n".join(lines)


def _snapshot(project: Path, record: dict) -> None:
    content = serialize(record)
    document = render_record(record)
    version = project / "versions" / f"{record['revision']:04d}"
    version.mkdir(parents=True, exist_ok=False)
    (version / "record.json").write_text(content, encoding="utf-8", newline="")
    (version / "design.md").write_text(document, encoding="utf-8", newline="")
    if (project / "sources.md").exists():
        (version / "sources.md").write_bytes((project / "sources.md").read_bytes())


def create_project(destination: Path, title: str, brief: str, source: Path | None = None) -> Path:
    if not title.strip() or not brief.strip():
        raise ValueError("标题和需求原话不能为空。")
    destination = Path(destination).absolute()
    source_text = None
    if source is not None:
        source = Path(source).resolve(strict=True)
        if destination.resolve().is_relative_to(source):
            raise ValueError("分析输出必须放在源项目目录之外。")
        source_text = scan_source(source)
    if destination.exists():
        raise FileExistsError(f"目标已存在，拒绝覆盖：{destination}")
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "schema_version": 1, "kind": "audit" if source is not None else "new", "state": "clarifying", "title": title,
        "brief": brief, "revision": 1, "created_at": now, "updated_at": now,
        "goal": "", "boundaries": "", "constraints": [],
        "claims": [{"id": "C1", "text": brief, "type": "user", "reference": "创建命令提供的需求原话",
                    "date": now[:10], "supports": "用户提出的目标与要求", "limits": "用户陈述，未核查实际能力。"}],
        "options": [], "recommendation": None, "workflow": "", "architecture": "", "tasks": [],
        "assumptions": [], "open_questions": [],
        "analysis": {"composition": "", "purpose": "", "scenarios": "", "coverage": "", "findings": []},
        "source": str(source) if source is not None else None,
        "source_sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest() if source_text else None,
        "revision_reason": "首次记录", "changed_fields": [],
    }
    content = serialize(record)
    document = render_record(record)
    destination.mkdir(parents=True, exist_ok=False)
    if source_text is not None:
        # newline='' preserves the bytes hashed above on Windows as well.
        (destination / "sources.md").write_bytes(source_text.encode("utf-8"))
    (destination / "record.json").write_text(content, encoding="utf-8", newline="")
    (destination / "design.md").write_text(document, encoding="utf-8", newline="")
    _snapshot(destination, record)
    return destination


def safe_file(project: Path, relative: str) -> Path:
    path = Path(project)
    for part in Path(relative).parts:
        if part in ("..", ".") or Path(part).is_absolute():
            raise ValueError("项目内部路径不允许越界。")
        path = path / part
        if is_link(path):
            raise ValueError(f"记录文件或目录不能是链接：{path}")
    return path


def read_record(project: Path, relative: str = "record.json") -> dict:
    path = safe_file(project, relative)
    if path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("记录文件超过 2 MiB 上限。")
    with path.open("rb") as stream:
        raw = stream.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("记录文件超过 2 MiB 上限。")
    record = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(record, dict) or record.get("schema_version") != 1 or record.get("kind") not in ("new", "audit"):
        raise ValueError("记录类型或版本不受支持。")
    return record


def version_numbers(project: Path) -> list[int]:
    folder = safe_file(project, "versions")
    numbers = []
    for path in folder.iterdir():
        if re.fullmatch(r"\d{4,}", path.name):
            if is_link(path) or not path.is_dir():
                raise ValueError("版本目录不能是链接或普通文件。")
            numbers.append(int(path.name))
    numbers.sort()
    if not numbers or numbers != list(range(1, len(numbers) + 1)):
        raise ValueError("版本记录不连续，需先恢复原始版本目录。")
    return numbers


def verify_sources(project: Path, record: dict) -> None:
    if record.get("kind") == "audit":
        path = safe_file(project, "sources.md")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != record.get("source_sha256"):
            raise ValueError("资料地图已变化，不能继续当作原来源快照。请另建分析记录。")


def _replace_text(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                     prefix=".design-assistant-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def save_revision(project: Path, reason: str) -> int:
    if not reason.strip():
        raise ValueError("修订原因不能为空。")
    project = Path(project).resolve(strict=True)
    record = read_record(project)
    latest = version_numbers(project)[-1]
    previous = read_record(project, f"versions/{latest:04d}/record.json")
    if record.get("revision") != latest:
        raise ValueError("工作记录的 revision 与最新快照不一致。")
    for field in ("source", "source_sha256", "created_at", "kind"):
        if record.get(field) != previous.get(field):
            raise ValueError(f"来源或类型字段 {field} 不能在修订中替换，请另建项目。")
    verify_sources(project, record)
    ignored = {"revision", "updated_at", "revision_reason", "changed_fields"}
    changed = sorted(key for key in set(record) | set(previous)
                     if key not in ignored and record.get(key) != previous.get(key))
    record.update(revision=latest + 1, updated_at=datetime.now(timezone.utc).isoformat(),
                  revision_reason=reason.strip(), changed_fields=changed)
    try:
        document = render_record(record)
    except (KeyError, TypeError) as error:
        raise ValueError(f"记录结构损坏，无法生成修订：{error}") from error
    safe_file(project, "design.md")
    _snapshot(project, record)
    _replace_text(safe_file(project, "record.json"), serialize(record))
    _replace_text(safe_file(project, "design.md"), document)
    return latest + 1
