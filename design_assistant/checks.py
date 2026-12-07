"""Structural checks only. These checks cannot judge evidence or design semantics."""

import re


def check_record(record: dict) -> list[str]:
    errors = []
    if not isinstance(record, dict):
        return ["record 必须是 JSON 对象。"]

    def text(value, path):
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{path} 需要非空文字。")

    def items(value, path):
        if not isinstance(value, list):
            errors.append(f"{path} 必须是列表。")
            return []
        return value

    def indexed(name, prefix):
        result = {}
        for i, entry in enumerate(items(record.get(name), name)):
            if not isinstance(entry, dict):
                errors.append(f"{name}[{i}] 必须是对象。")
                continue
            identifier = entry.get("id")
            if not isinstance(identifier, str) or not re.fullmatch(prefix + r"[1-9]\d*", identifier):
                errors.append(f"{name}[{i}].id 需要 {prefix} 加正整数。")
            elif identifier in result:
                errors.append(f"重复编号：{identifier}。")
            else:
                result[identifier] = entry
        return result

    def refs(value, known, path, required=True):
        values = items(value, path)
        if required and not values:
            errors.append(f"{path} 至少需要一个关联。")
        for ref in values:
            if not isinstance(ref, str) or ref not in known:
                errors.append(f"{path} 引用了未知编号 {ref!r}。")
        return values

    if record.get("schema_version") != 1:
        errors.append("不支持的 schema_version，应为 1。")
    kind = record.get("kind")
    if kind not in ("new", "audit"):
        errors.append("kind 应为 new 或 audit。")
    state = record.get("state")
    if state not in ("clarifying", "conditional", "recommended"):
        errors.append("state 应为 clarifying/conditional/recommended。")
    elif state == "clarifying":
        errors.append("理解仍待澄清，当前记录保留为草稿。可补齐设计或写明条件方案后交付。")
    for field in ("title", "brief", "goal", "boundaries", "revision_reason"):
        text(record.get(field), field)
    if type(record.get("revision")) is not int or record["revision"] < 1:
        errors.append("revision 应为正整数。")
    claims = indexed("claims", "C")
    constraints = indexed("constraints", "L")
    options = indexed("options", "S")
    tasks = indexed("tasks", "T")
    if not claims:
        errors.append("claims 至少需要一条有来源的依据。")
    for identifier, claim in claims.items():
        for key in ("text", "reference", "date", "supports", "limits"):
            text(claim.get(key), f"{identifier}.{key}")
        if claim.get("type") not in ("user", "source", "runtime", "business"):
            errors.append(f"{identifier}.type 应为 user/source/runtime/business。")
    for identifier, limit in constraints.items():
        text(limit.get("text"), f"{identifier}.text")
        refs(limit.get("claims"), claims, f"{identifier}.claims")
    recommendation = record.get("recommendation")
    if recommendation is not None and (not isinstance(recommendation, str) or recommendation not in options):
        errors.append("recommendation 需要引用已有方案编号，或为 null。")
    for identifier, option in options.items():
        for key in ("title", "responsibilities", "tradeoffs"):
            text(option.get(key), f"{identifier}.{key}")
        refs(option.get("claims"), claims, f"{identifier}.claims")
        checked = {}
        for entry in items(option.get("constraint_checks"), f"{identifier}.constraint_checks"):
            if not isinstance(entry, dict):
                errors.append(f"{identifier}.constraint_checks 中每项应为对象。")
                continue
            ref = entry.get("constraint")
            if not isinstance(ref, str) or ref not in constraints:
                errors.append(f"{identifier} 引用了未知限制 {ref!r}。")
                continue
            if ref in checked:
                errors.append(f"{identifier} 对 {ref} 有重复检查。")
            checked[ref] = entry
            if entry.get("status") not in ("met", "unmet", "unknown"):
                errors.append(f"{identifier}/{ref} 状态应为 met/unmet/unknown。")
            text(entry.get("explanation"), f"{identifier}/{ref}.explanation")
        if state == "conditional":
            text(option.get("condition"), f"{identifier}.condition")
        if identifier == recommendation or state == "conditional":
            for ref in constraints:
                if checked.get(ref, {}).get("status") != "met":
                    errors.append(f"推荐方案 {identifier} 未说明满足明确限制 {ref}。")
    for field in ("assumptions", "open_questions"):
        for i, value in enumerate(items(record.get(field), field)):
            text(value, f"{field}[{i}]")
    for identifier, task in tasks.items():
        text(task.get("title"), f"{identifier}.title")
        text(task.get("done_when"), f"{identifier}.done_when")
        refs(task.get("depends_on"), tasks, f"{identifier}.depends_on", required=False)
    # Kahn's algorithm avoids recursion limits on malformed or long task graphs.
    pending = {identifier: set(ref for ref in task.get("depends_on", []) if isinstance(ref, str) and ref in tasks)
               for identifier, task in tasks.items() if isinstance(task.get("depends_on"), list)}
    while pending:
        ready = {identifier for identifier, deps in pending.items() if not deps}
        if not ready:
            errors.append("tasks 存在循环依赖。")
            break
        pending = {identifier: deps - ready for identifier, deps in pending.items() if identifier not in ready}
    if kind == "new":
        if not options or (state == "recommended" and recommendation is None):
            errors.append("新项目设计需要方案比较，以及当前推荐或明确的条件分支。")
        for field in ("workflow", "architecture"):
            text(record.get(field), field)
        if not tasks:
            errors.append("新项目设计需要带完成条件的实施拆解。")
    if kind == "audit":
        analysis = record.get("analysis")
        if not isinstance(analysis, dict):
            errors.append("analysis 必须是对象。")
        else:
            for key in ("composition", "purpose", "scenarios", "coverage"):
                text(analysis.get(key), f"analysis.{key}")
            for finding in items(analysis.get("findings"), "analysis.findings"):
                if not isinstance(finding, dict):
                    errors.append("analysis.findings 中每项应为对象。")
                    continue
                text(finding.get("text"), "finding.text")
                text(finding.get("suggestion"), "finding.suggestion")
                refs(finding.get("claims"), claims, "finding.claims")
    return errors
