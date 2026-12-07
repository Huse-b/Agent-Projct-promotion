def complete_new(record):
    """A hand-written business example, independent of the implementation."""
    record.update({
        "state": "recommended",
        "goal": "每周五在内网生成周报，供负责人阅读。",
        "boundaries": "只设计汇总流程，不代发邮件或执行脚本。",
        "constraints": [{"id": "L1", "text": "数据不得离开内网", "claims": ["C1"]}],
        "options": [{
            "id": "S1", "title": "复用内网工具", "responsibilities": "人工按周触发现有汇总工具。",
            "tradeoffs": "维护量低，仍需人工发起。", "claims": ["C1"],
            "constraint_checks": [{"constraint": "L1", "status": "met", "explanation": "输入、处理、存储均限定在内网。"}],
        }],
        "recommendation": "S1",
        "workflow": "flowchart LR\n  A[人工触发] --> B[内网汇总] --> C[周报]",
        "architecture": "flowchart LR\n  A[内网文件] --> B[已有汇总工具] --> C[内网结果]",
        "tasks": [{"id": "T1", "title": "核对统计口径", "done_when": "负责人确认一周起止和字段。", "depends_on": []}],
        "assumptions": ["已有工具支持按指定区间汇总，尚未实际核查。"],
        "open_questions": ["现有工具是否支持周区间，只影响复用方式。"],
    })
    return record
