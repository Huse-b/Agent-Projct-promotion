"""Export recorded documents, never a recursive copy of a project directory."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

from .checks import check_record
from .records import read_record, safe_file, verify_sources, version_numbers


def _read_document(project: Path, relative: str) -> bytes:
    path = safe_file(project, relative)
    with path.open("rb") as stream:
        data = stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise ValueError(f"设计包文件超过 2 MiB：{relative}")
    return data


def export_pack(project: Path, destination: Path) -> Path:
    project = Path(project).resolve(strict=True)
    destination = Path(destination).absolute()
    record = read_record(project)
    errors = check_record(record)
    if errors:
        raise ValueError("记录尚不能作为完整交付：\n" + "\n".join(errors))
    versions = version_numbers(project)
    latest = read_record(project, f"versions/{versions[-1]:04d}/record.json")
    if record != latest:
        raise ValueError("工作记录有未保存的修改，请先运行 revise 并填写原因。")
    verify_sources(project, record)
    if record.get("source") and destination.resolve().is_relative_to(Path(record["source"]).resolve()):
        raise ValueError("设计包输出必须放在源项目目录之外。")
    payload = {}
    root_files = ["record.json", "design.md"]
    if record["kind"] == "audit":
        root_files.append("sources.md")
    for name in root_files:
        payload[name] = _read_document(project, name)
    for version in versions:
        prefix = f"versions/{version:04d}"
        past = read_record(project, f"{prefix}/record.json")
        if past.get("revision") != version or past.get("kind") != record["kind"]:
            raise ValueError(f"版本 {version} 的元数据不一致。")
        verify_sources(safe_file(project, prefix), past)
        for name in root_files:
            payload[f"{prefix}/{name}"] = _read_document(project, f"{prefix}/{name}")
    if payload["design.md"] != payload[f"versions/{versions[-1]:04d}/design.md"]:
        raise ValueError("设计文档有未保存的修改，请通过 record.json 修订并运行 revise。")
    manifest = {
        "schema_version": 1, "title": record["title"], "revision": record["revision"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "verification_scope": "结构、关联及文件完整性；不证明语义正确、业务确认或运行效果。",
        "sha256": {name: hashlib.sha256(data).hexdigest() for name, data in sorted(payload.items())},
    }
    payload["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Opening exclusively happens before the try so an existing user's file is never removed.
    stream = destination.open("xb")
    try:
        with stream, zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(payload.items()):
                archive.writestr(name, data)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination
