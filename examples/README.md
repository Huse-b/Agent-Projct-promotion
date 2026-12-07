# 示例与复现

这些是虚构演示资料，不是用户的新需求，也不代表已经实现案例应用或证实设计效果。

## 新项目：个人阅读清单

`reading-list/brief.md` 为本次示例原话，`reading-list/runtime.txt` 为开发机只读环境核查。`record.json`、`design.md`、`versions/` 与 `reading-list.zip` 由实际执行 `new → 填充记录 → revise → check → pack` 生成。快照 1 是保留原话的草稿，快照 2 是完成的设计建议。

从项目根目录可运行 `python -m design_assistant check examples/reading-list --json`。要重做，使用新的输出目录创建记录，按 Skill 完成设计再保存导出；工具不会覆盖已存在的目录或 ZIP。示例里的推荐是助手建议，不是用户批准。

## 旧项目：静态分析用工程

`audit-source/` 是刻意保持很小的演示源码。独立审查者按 `skills/project-design-assistant/SKILL.md` 实际只读核查并完成 `audit → 填写分析 → revise → check → pack`，生成 [分析记录](audit-analysis/record.json)、[可读分析](audit-analysis/design.md) 和[分析包](audit-analysis.zip)，随后保存在本目录。输出在源目录外，源码哈希前后一致，未运行或导入案例。目录地图只负责发现文件，不代替读取代码。

```powershell
python -m design_assistant check examples/audit-analysis --json
```

报告包含两份文件的入口与数据流、资料声明的目的、静态支持的用途及两条有行号依据的建议。该示例有两个记录版本，ZIP 共 10 项，载荷哈希可按 `manifest.json` 核对。纯分析生成的文档目前仍显示空设计章节，这是已记录的轻度显示问题，不代表需要继续实施案例。

源码用途和改进意见仅用于演示分析方法，不能据此要求开发该案例。来源地图保存生成时的绝对路径，表示该次核查来源；移动设计包后该路径不会自动变成新来源。
