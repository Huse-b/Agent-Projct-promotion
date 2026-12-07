# 项目设计助手

本地核心 v0.1.0：帮助宿主模型保存新项目设计、旧项目只读分析、修订和交接包。模型负责理解与方案判断，Python 工具负责记录和检查。当前开发进度与各阶段报告见 [项目进度](docs/progress/README.md)。

## 在对话里使用

让能读写本地文件、执行命令的宿主助手读取 [项目 Skill](skills/project-design-assistant/SKILL.md)，然后自然描述需求。例如：

> 使用 skills/project-design-assistant/SKILL.md，帮我设计一个单人使用、数据只在本机保存的阅读清单工具。

> 使用 skills/project-design-assistant/SKILL.md，只读分析这个本地项目的构成、目的、用途和问题，写明依据与改进建议。

助手负责填写结构记录，用户无需编辑 JSON。入口目前是仓库内文件，没有全局安装 Skill 或注册 `/design`。不绑定模型 API；登录、Key 和可用工具由所用宿主决定，这份核心不会提供或继承其他服务的登录。

## 本地命令

需要 Python 3.12+，仅标准库，无运行依赖安装步骤。先进入包含 `design_assistant/` 的项目根目录，在 PowerShell 中运行：

```powershell
python -m design_assistant --help
python -m design_assistant new --title "阅读清单" --brief "单人使用，本机保存阅读记录" --output "work/阅读清单"
python -m design_assistant audit "D:\源项目" --output "work/旧项目分析"
```

`new`、`audit` 创建的是草稿；目录扫描不等于完成设计或分析。长原话可用 UTF-8 文件传 `--brief-file`，它与 `--brief` 互斥。旧项目分析的输出必须在源目录之外，已有输出目录拒绝覆盖。

由宿主模型按 [记录格式](skills/project-design-assistant/references/record-format.md) 补齐 `record.json` 后：

```powershell
python -m design_assistant revise "work/阅读清单" --reason "依据需求完成方案比较与实施拆解"
python -m design_assistant check "work/阅读清单"
python -m design_assistant pack "work/阅读清单" --output "work/阅读清单-v2.zip"
```

修订自动生成 `design.md` 并保留完整旧版本。直接修改生成的文档不会更新记录。导出要求工作记录已保存、结构检查通过；已有 ZIP 拒绝覆盖，需用新名称。各子命令均支持 `--json`；正常返回 0，结构不完整返回 1，文件或输入错误返回 2（错误信息写入 stderr）。

## 可查看的示例

[个人阅读清单](examples/reading-list/design.md) 是虚构需求的完整设计示例，展示原话、限制和依据、方案比较、流程与架构、任务及修订历史。对应 [记录](examples/reading-list/record.json) 和 [设计包](examples/reading-list.zip) 可以直接查看；它不包含阅读清单应用的实现。

```powershell
python -m design_assistant check examples/reading-list --json
```

`examples/audit-source/` 是只读分析用的虚构小项目。[完整分析](examples/audit-analysis/design.md) 和[分析包](examples/audit-analysis.zip) 来自独立审查者实际使用 Skill 的结果，包含来源位置、发现与建议；未运行案例或修改其源码。示例与实际操作说明见 [示例说明](examples/README.md)。

## 核查边界

- 两个入口：新项目设计和旧项目只读分析；旧项目单纯分析无需重建方案。条件方案可以不选唯一推荐。程序不执行目标项目或自动修改它。
- 扫描最多 500 个文件、8 层目录，单文件发现摘录上限 128 KiB，摘录最多前 30 行；默认排除依赖/构建目录、常见凭据名、符号链接和 Windows junction。地图会标明跳过、截断及读取错误。其他普通文件仍可能含敏感内容，应按需要选读和交付。
- `check` 检查字段、编号、引用、限制声明和任务依赖，不判断依据真假、方案可行性或图的语义。`pack` 只收录明确的记录、文档、来源地图和版本；不会递归复制源代码或额外附件。
- SHA256 清单用于核对包内文件变化，不代表身份认证。版本快照按本地文件约定保留；当前按单个写入者使用，多进程并发、磁盘故障后的自动恢复没有承诺。
- 本轮交付是共用核心和仓库内工作流入口。网站改造、插件、部署及真实业务效果不在本轮完成声明内，尚未定长期宿主形态。

## 验证与协作

```powershell
python -m unittest discover -s tests -v
```

测试使用临时目录，覆盖创建、只读扫描边界、关联检查、修订和命令行导出。当前 Windows 不能创建文件符号链接时，对应测试会明确跳过，不能当作已验证通过。具体结果以 [阶段报告](docs/progress/README.md) 为准。

Claude 主导整体方案，Codex 编写代码并临时代接额度耗尽的 CodeBuddy。项目规则见 [AGENTS.md](AGENTS.md)，实施范围见 [实施计划](docs/superpowers/plans/2026-12-06-project-design-assistant-core.md)。每完成一个阶段，新增阶段报告并更新进度索引。
