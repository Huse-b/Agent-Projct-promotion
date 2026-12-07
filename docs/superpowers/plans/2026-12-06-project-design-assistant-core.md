# 项目设计助手本地核心 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 交付可本地运行的新项目设计、旧项目只读分析、修订与设计包导出工具，并提供给宿主模型使用的工作流入口。

**Architecture:** 模型在宿主中负责理解和方案判断；Python 本地工具负责记录、关联校验、版本留存和导出。共用核心不绑定网站、插件或模型 API；仓库内 Skill 是可直接指向文件的使用入口，不宣称注册了宿主斜杠命令。

**Tech Stack:** Python 3.12+，标准库，Markdown、JSON、ZIP。已有 Python 3.13.2，无需安装运行依赖。

**Spec:** `docs/superpowers/specs/2026-12-04-project-design-assistant-construction.md`，以及根目录 `AGENTS.md` 的推进规则（2026-12-07 补入阶段报告要求）。

## Global Constraints

- 两个入口均交付；旧项目只读分析，不执行目标项目或自动改代码。
- 用户于 2026-12-06 在建设设计交付后指示“继续开始”，本轮开始可逆的本地共用核心实现；不记为用户已选择 A/B/C、同意后置范围或授权部署。
- Claude 主导整体方案；Codex 实现并临时代接 CodeBuddy。冻结 v0.2 规格及回放不修改。
- 模型判断和本地结构校验分别展示；工具不声称验证了业务可行性、图的正确性或运行效果。
- 使用临时目录测试；当前目录没有 Git 仓库，不创建虚假提交/分支或依赖 Git 工作流。

## Review Focus

- 中文、空格路径和已存在目标：保持原文，拒绝覆盖。Task 1 测试。
- 旧项目中的符号链接、junction、敏感配置和超大目录：不越界读取、不写回源目录，输出明确扫描边界。Task 1 测试。
- 推荐方案引用丢失、约束未满足、任务循环依赖：校验失败，不能导出成完整设计包。Task 2 测试。
- 修订时已有约束发生删除或变更：保存原快照和原因，记录差异，不静默覆盖。Task 2 测试。
- 工作文件未存版本、附件路径被篡改、导出文件已存在：导出拒绝或只读取工具定义的已记录文件，不打包源代码/额外私密文件。Task 3 测试。

## 文件边界与接口

- `design_assistant/records.py`：创建记录、生成文档、保存版本，`create_project(destination: Path, title: str, brief: str, source: Path | None = None) -> Path`、`save_revision(project: Path, reason: str) -> int`。
- `design_assistant/sources.py`：`scan_source(source: Path) -> str`，只读、有数量/大小/深度边界的目录地图，内容当作资料。
- `design_assistant/checks.py`：`check_record(record: dict) -> list[str]`，关联、完整性和任务依赖检查。
- `design_assistant/export.py`：`export_pack(project: Path, destination: Path) -> Path`，校验后导出明确文件白名单与 SHA256 清单。
- `design_assistant/__main__.py`：`python -m design_assistant new/audit/revise/check/pack`，中文可读结果，错误退出码非零。
- `skills/project-design-assistant/SKILL.md`：供现有模型执行实际设计流程，链接 JSON 格式说明；模型填写记录，用户不用填表。
- `skills/project-design-assistant/references/record-format.md`：字段、类型和最小完整记录示例。
- `README.md`：运行方式、两个入口和边界。`tests/`：标准库 unittest，包含 CLI 的完整用户路径。

## Task 1: 创建两个入口和只读资料地图

- [x] 写临时目录测试：新项目保留中文原话；目标已存在不覆盖；audit 生成来源地图而源目录哈希不变；跳过敏感文件、目录链接且拒绝在源项目内生成结果。
- [x] 运行 `python -m unittest discover -s tests -p test_records.py -v`，确认因为缺少入口而失败。
- [x] 实现 `create_project()`、`scan_source()` 和初始文档生成。初稿保留空字段，不从目录猜测业务结论；版本 1 保存原始记录和文档。
- [x] 同命令验证通过；记录结果后进入下一任务。

## Task 2: 关联检查与有原因的修订

- [x] 写测试：完整新设计/旧分析可校验；拒绝未满足硬限制的推荐、未知证据 ID、重复 ID、缺完工标准、循环依赖；保存修订后能找回旧原话、旧限制和变更原因。
- [x] 运行 `python -m unittest discover -s tests -p test_checks.py -v`，确认失败，再实现 `check_record()`。
- [x] 运行 `python -m unittest discover -s tests -p test_revisions.py -v`，确认失败，再实现 `save_revision()`；修订快照不可覆盖，原因必填，记录相对前一版的字段变化。
- [x] 运行 `python -m unittest discover -s tests -v` 确认全套通过。结构检查不替代方案语义评审。

## Task 3: CLI、设计包与宿主入口

- [x] 写集成测试：调用 new/audit → 模型式填充记录 → check → revise → pack；断言 ZIP 包含设计、记录、版本和校验清单；已存在 ZIP、未记录的改动、链接文件和越界附件不进入结果。
- [x] 先运行 `python -m unittest discover -s tests -p test_cli.py -v`，确认失败，再实现 CLI 与导出；没有网络调用、自动运行目标项目或全局安装。
- [x] 使用 `skill-creator` 与 `writing-for-agents` 编写仓库内工作流入口、格式说明和 README。用户用自然语言启动；`/design` 只保留为原设计的界面概念，不冒充已注册命令。
- [x] 运行全套测试、Skill 校验和一次独立的临时目录实际操作；形成一个可读的已完成示例设计包。（修复后 Python 3.12/3.13 各 28 项中 27 通过、1 项因符号链接权限跳过；两个入口均有实际示例。）
- [x] 将实际产物与必要限制交给 Claude 作一轮方案对照；独立代码审查发现的重要问题补测试修复，完成后收口，不无限追加样本。（Claude 已回传本轮可交付；阶段 3 报告与进度索引已完成。）

## 本轮完成条件

两个入口、修订和导出均可实际运行；完整示例可打开；失败输入不会覆盖原资料或导出虚假完整结果。未完成的宿主适配和未验证业务效果明确列出。本轮到可用核心交付，不将上线、网站改造、API 登录或资料同步混入任务。
