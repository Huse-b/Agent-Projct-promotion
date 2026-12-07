# record.json 格式（schema_version = 1）

先运行 `new` 或 `audit` 生成字段，再由宿主模型填写。JSON 编码为 UTF-8（可读取 BOM），单份记录上限 2 MiB。用户不需要填写 JSON。

## 工作文件与版本

`record.json` 是待编辑的工作记录；`design.md` 由工具生成；`versions/0001/` 起保存完整快照。编辑后用 `revise --reason` 保存下一版，版本从当前值递增。可以保存尚未完整的草稿，`check` 和 `pack` 会拦截未完成的交付。

| 字段 | 类型与含义 |
| --- | --- |
| `schema_version` | 整数 1，工具管理 |
| `kind` | `new` 或 `audit`，创建后不换类型 |
| `state` | `clarifying` 待澄清；`conditional` 条件方案；`recommended` 已有建议或完成分析 |
| `title`, `brief` | 非空文字：标题与需求原话；改原话时必须保存原因与历史 |
| `goal`, `boundaries` | 非空文字：目标、范围及不在本次交付中的事项 |
| `constraints` | 硬限制列表，格式见下文 |
| `claims` | 至少一条有来源的依据列表 |
| `options` | 方案列表；旧项目单纯分析可为 `[]` |
| `recommendation` | 已有方案的 S 编号或 `null` |
| `workflow`, `architecture` | Mermaid 正文字符串，不含代码围栏；新设计两者均需非空 |
| `tasks` | 实施任务列表；新设计需至少一项，单纯分析可为 `[]` |
| `assumptions`, `open_questions` | 文字列表，没有时为 `[]` |
| `analysis` | 旧项目分析对象；新项目保留生成的空对象 |
| `revision`, `created_at`, `updated_at`, `revision_reason`, `changed_fields` | 版本、时间、原因、变化字段，由工具管理；修订原因传给 CLI |
| `source`, `source_sha256` | 创建时的本地源目录和资料地图摘要；新设计为 `null`，分析由工具管理 |

`clarifying` 无法通过完整交付检查。新设计在 `recommended` 时须指定推荐方案；在 `conditional` 时可保持 `null`，但每个方案须有成立条件且逐项声明满足全部硬限制。`recommended` 不是用户批准，也不是运行验证。

## 依据 C、限制 L、方案 S、任务 T

编号为对应字母加正整数，例如 `C1`、`L2`。同类编号唯一；列表中的引用必须存在。保留已有条目身份，避免修订时把相同编号悄悄改成不同事项。

```json
{
  "id": "C1",
  "text": "用户要求数据保存在本地",
  "type": "user",
  "reference": "本次需求原话；可访问时给文件位置或消息出处",
  "date": "2026-12-07",
  "supports": "本地存储是硬限制",
  "limits": "不能据此证明选定实现已满足限制"
}
```

`type` 可为 `user`（用户陈述）、`source`（来源资料）、`runtime`（实际运行）、`business`（业务或设计判断）。所有类型均需文字、出处、日期或版本、支持内容与未覆盖范围。结论引用的依据必须真正支持它；程序只检查引用是否存在。

```json
{
  "id": "L1",
  "text": "数据不得离开本机",
  "claims": ["C1"]
}
```

```json
{
  "id": "S1",
  "title": "本地 CSV 文件",
  "responsibilities": "把数据读写和导出限定在本机文件。",
  "tradeoffs": "结构简单；并发、跨设备同步不在此方案内。",
  "claims": ["C1"],
  "constraint_checks": [
    {"constraint": "L1", "status": "met", "explanation": "设计只包含本地读写；实际实现仍须验证无外发。"}
  ]
}
```

限制检查的 `status` 为 `met`、`unmet` 或 `unknown`。推荐方案及所有条件分支的每条硬限制都要有一项 `met` 和说明；其他备选可以指出不满足或未知。条件方案额外填写非空 `condition`，例如“仅在负责人确认已有工具支持所需字段时使用”。不要为了通过检查把实际未知改写为满足。

```json
{
  "id": "T1",
  "title": "定义本地记录格式",
  "done_when": "给出带中文与逗号的样本，按确定的格式读写后内容一致。",
  "depends_on": []
}
```

后续任务用 `depends_on: ["T1"]` 声明依赖，禁止未知编号及循环依赖。`done_when` 写可观察的结果，不能仅写“完成开发”。

## 旧项目分析

```json
{
  "composition": "已读取的入口、模块和依赖构成",
  "purpose": "资料描述的目的；缺少业务确认时说明",
  "scenarios": "可以从资料支持的用途及适用场景",
  "coverage": "实际读取的文件和行号、未读取部分、是否运行及扫描限制",
  "findings": [
    {
      "text": "有具体位置支持的问题或观察",
      "claims": ["C2"],
      "suggestion": "与该观察相称的改进建议及未验证部分"
    }
  ]
}
```

四个文字字段必填，`findings` 可空；列表非空时每条需要依据和建议。纯分析无需补虚构的重建设计。资料地图是创建时的静态快照，后续人工读取的依据要另行写入 `claims`；源文件不会自动进入设计包。

## 完整参考与检查边界

完整的新设计记录见 [阅读清单示例](../../../examples/reading-list/record.json)，对应 [可读设计](../../../examples/reading-list/design.md) 保留初稿和完成设计两个版本。可从根目录运行：

```powershell
python -m design_assistant check examples/reading-list --json
```

结构检查不判断业务真实性、不解析 Mermaid 是否正确，不会发现所有新增职责或证明实施成本。`pack` 进一步检查工作记录与最新快照一致、来源地图摘要一致、文件白名单、文档大小及链接。包的 SHA256 用于发现文件变化，并非身份签名或业务验收。

同一记录目录按单个写入者使用，先保存再导出。遇到写入中断或版本不连续，应保留现场并检查现有版本，不能删除历史、强改版本号来掩盖错误。
