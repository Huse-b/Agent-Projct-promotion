# 本地共用核心独立审查

审查日期：2026-12-07。范围：design_assistant/、tests/、skills/project-design-assistant/、README.md、examples/。依据为 2026-12-06 实施计划及 2026-12-04 建设设计草案；行号对应本轮审查时实现。工作区未作代码或文档修改；测试缓存除外，生成物仅位于当前临时目录。

职责仍按项目约定：Claude 主导整体方案；Codex 负责核心实现并临时代接额度耗尽的 CodeBuddy。本报告提供核验结果，不替代 Claude 的整体方案判断，也不扩大案例实施或宿主形态的授权。

实现较清晰地分开宿主模型判断与本地记录、检查、导出；白名单 ZIP、独占创建目标、版本保留、源目录外输出等主要路径已能实际运行。

Critical：未发现。

Important：

1. sources.py:82-85 对文件上限的截断报告可能漏报。复现目录 boundary-repros/source-with-siblings/ 的 a/ 有 500 个普通文件，b/ 另有一个 omitted.txt。scan_source 收录 a/ 后退出，但当前 a/ 的 dirs 为空，truncated 没有置为 True；结果遗漏 b/omitted.txt，却写“实际收录 500 个文件，跳过 0 项；达到边界：否”。这会误报分析覆盖范围。建议达到文件上限并停止整个 walk 时保守标记达到边界，或正确判断剩余待遍历项。复现地图：boundary-repros/truncated-sources.md；机器结果：boundary-repros/results.json。

2. records.py:98-104 在创建时未检查自身生成的记录大小。使用 1,100,000 个 ASCII x 的 UTF-8 --brief-file 执行 new，返回 0/ok:true，但因为原话同时存入 brief 与 C1.text，record.json 达 2,200,980 bytes，超过 read_record 的 2 MiB 上限。紧接着 check 与 revise 都返回 2，提示“记录文件超过 2 MiB 上限”，新建记录无法继续使用。建议在创建目标目录之前校验完整序列化记录的字节数，并给出明确失败结果，保持输入原文件与已有目录不变。复现目录：boundary-repros/large-record/；输入：boundary-repros/large-brief.txt；机器结果同上。

Minor：

1. records.py:39-52 无条件为纯 audit 渲染空的方案比较、实施拆解以及两幅“%% 待设计”图。按 Skill 完成且 check/pack 通过的纯分析报告仍呈现未完成设计占位。建议在 audit 没有方案、图或任务时隐藏这些可选章节，或显示为不适用。本轮 audit-record/design.md 已实际观察到。

验证：

- python -X utf8 -m unittest discover -s tests -v：总计 25 项；通过 24，跳过 1，失败 0。跳过项为 Windows 环境未能创建文件符号链接的导出测试。目录链接测试在创建失败时允许继续，因此不能把该测试通过视为真实链接拒绝已覆盖；本轮未另测 junction。
- python -X utf8 -m design_assistant check examples/reading-list --json：返回 0，ok:true。
- 检查现有 reading-list.zip 的全部 manifest 摘要与工作区示例文件：均一致。

实际入口核查：

已读取项目 Skill 和 record-format，按其中的 audit 工作流只读核查 examples/audit-source/README.md:1-5 与 sum_hours.py:1-14。未运行或导入案例程序。分析覆盖构成、资料说明的目的、静态支持的用途、入口与数据流，记录缺参和输入异常处理的两条具体问题；全部问题与建议通过 C4/C5 引用源码位置，并明确未实测、未获业务确认及精度规则未知。

audit、revise、check、pack 四次 CLI 均返回 0；记录为 revision 2，原版本保留。ZIP 总计 10 项：根目录 record.json/design.md/sources.md，0001 与 0002 各自对应三文件，以及 manifest.json。9 个载荷文件均被清单覆盖，SHA256 全匹配，无源码或其他附件。源目录两份文件的前后 SHA256 完全一致。

产物：

- C:/Users/cds/AppData/Local/Temp/design-assistant-independent-review-9g9sg85_/audit-record/record.json
- C:/Users/cds/AppData/Local/Temp/design-assistant-independent-review-9g9sg85_/audit-record/design.md
- C:/Users/cds/AppData/Local/Temp/design-assistant-independent-review-9g9sg85_/audit-analysis.zip
- C:/Users/cds/AppData/Local/Temp/design-assistant-independent-review-9g9sg85_/cli-results.json
- C:/Users/cds/AppData/Local/Temp/design-assistant-independent-review-9g9sg85_/entry-verification.json

未覆盖与暂不判断：真实用户业务可行性、方案语义和 Mermaid 渲染、案例程序运行效果、性能、跨平台、多写入者和中断恢复、全量安全审计、全局 Skill 安装、A/B/C 长期宿主选择、网站/API/登录与部署。原因分别是本轮结构与只读入口审查边界、明确不运行案例的要求，以及当前阶段没有相应实现或授权。没有把缺少这些结果当成本地核心已知缺陷。

评估：主要闭环可运行，建议先修复两项 Important 再交付本轮核心；Minor 可随后改善。本报告记录发现时的实现，不对后续修复作未验证的通过声明。