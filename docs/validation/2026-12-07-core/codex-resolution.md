# 本地核心核验与审查问题处理

2026-12-07。Codex 实施；[独立审查原报告](independent-review.md)对应修复前文件，原文保留。整体方案仍由 Claude 判断，本记录不冒充其结论。

## 本轮审查与修复

| 发现 | 复现和处理 | 当前结果 |
| --- | --- | --- |
| Important：达到 500 文件上限时漏报后续兄弟目录未扫描 | 在 `a/` 放 500 文件，`b/` 放额外文件；原实现遗漏 `b/` 却报未达边界。新增 `test_source_map_marks_cap_before_unvisited_sibling_directory` 先失败；现在停止遍历时保守标记达到边界，不再声称完整覆盖 | 定向及全套通过 |
| Important：创建可生成超过自身读取上限的记录 | 原话也写入用户依据，原实现未核对完整存储字节。新增 `test_oversized_serialized_record_is_rejected_before_creation` 先失败。序列化时检查完整 UTF-8 大小，建目录前预检；超限失败不留半成品目录 | 定向及全套通过 |
| 同一大小边界的修订写入 | 长修订原因同样可生成无法读取的记录。新增 `test_oversized_revision_metadata_keeps_history_intact` 先失败；现在版本目录创建前预检，超限保留原记录与历史。固定文件换行，避免 Windows 换行转换使写入大小偏离预检 | 定向及全套通过 |
| Minor：完成的纯分析仍显示空方案、图和任务章节 | 明确记录，留待显示优化；已有分析正文、依据和交接包完整，此项不要求重建案例或阻塞当前核心 | 本轮保留 |

审查者没有复评修复后的整个实现。本次按实施计划完成一轮独立审查和一次修复，以回归及全套结果核对修复，不扩大为循环评审。原问题的机器复现结果保存在 [results.json](boundary-repros/results.json)。

## 实际验证

- 修复后 `python -m unittest discover -s tests -v`（Python 3.13.2）：总计 28，27 通过、1 跳过、0 失败。
- 修复后 `py -3.12 -m unittest discover -s tests -v`：总计 28，27 通过、1 跳过、0 失败。
- `python -X utf8 C:/Users/cds/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/project-design-assistant`：`Skill is valid!`。`-X utf8` 用于校验器的默认读取编码。
- 新项目示例实际经过 `new → 填充 → revise → check → pack`，版本 2，ZIP 7 项，manifest 逐个匹配文件 SHA256；[可读设计](../../../examples/reading-list/design.md)及[包](../../../examples/reading-list.zip)。
- 独立审查者根据仓库内 Skill 完成旧项目静态分析，`audit/revise/check/pack` 均返回 0。源目录两份文件前后哈希一致，未运行或导入案例；ZIP 10 项，9 个载荷均被清单覆盖且哈希匹配，不含案例源码。[入口证据](entry-verification.json)、[命令结果](entry-cli-results.json)、[可读分析](../../../examples/audit-analysis/design.md)及[包](../../../examples/audit-analysis.zip)。复制到仓库后再次 `check` 返回 0。
- 实施者另行核对两个示例 ZIP 的 CRC、载荷摘要与保存文件一致；源目录摘要仍与独立核查一致。38 个当前文档本地链接可达；代码哈希及上述结果保存于 [delivery-checks.json](delivery-checks.json)。此数字对应记录当时文件，后续新增链接不包含在计数中。

文件符号链接测试因当前 Windows 无权创建而跳过；目录链接分支也不能仅凭测试通过断言已实际创建并覆盖，junction 尚未实测。没有测试真实业务效果、案例运行、Mermaid 渲染、其他系统、多写入者或中断恢复。结构检查不能判断业务真伪、方案可行性或用户是否采纳推荐。

本轮没有做 Skill 新旧版本效果对比，不声称优于直接对话。实际入口验证证明该次示例流程能完成，不代表在其他需求上均能给出合适设计。

## 方案核对与收口

Claude 已按[本轮任务](claude-task.md)完成[整体方案对照](../../superpowers/specs/2026-12-07-core-delivery-review.md)，判断本轮核心可交付，没有必须先修正的问题。阶段 3 报告与进度索引已完成。

补充具体检查范围：程序检查 L→C、S→C 引用、方案限制声明及 T→T 依赖；没有 S→T 直接引用字段。Claude 报告对编号链的概括以该实际范围为准，方案到任务的业务衔接由宿主核对。其余保留的显示问题和未验证项列入阶段报告。

回传后再次核对核心代码哈希及两个示例包，均与测试时保存的内容一致。本轮仅作文档收口，沿用上面的全套结果；A/B/C 长期形态、网站、登录与部署均未在此记录中作决定。
