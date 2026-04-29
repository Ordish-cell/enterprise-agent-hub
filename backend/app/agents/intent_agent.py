from typing import Any


class IntentAgent:
    """Classifies natural language requests into enterprise workflow intents."""

    def run(self, prompt: str) -> dict[str, Any]:
        normalized = prompt.lower().replace(" ", "")
        task_type = "general_business_report"
        output_format = "structured_markdown"
        needs_tools: list[str] = []
        risk_level = "medium"

        if any(keyword in normalized for keyword in ["续约", "客户", "沟通材料", "客户状态"]):
            task_type = "customer_renewal_risk"
            needs_tools = ["crm", "tickets", "usage", "payments"]
            risk_level = "high"
        elif any(keyword in normalized for keyword in ["周报", "项目", "进展", "风险", "下周计划"]):
            task_type = "project_weekly_report"
            needs_tools = ["project_status"]
            risk_level = "medium"
        elif any(keyword in normalized for keyword in ["用户反馈", "产品改进", "需求", "优先级"]):
            task_type = "user_feedback_analysis"
            needs_tools = ["feedback"]
            risk_level = "medium"
        elif any(keyword in normalized for keyword in ["线索", "转化率", "渠道", "销售运营", "复盘"]):
            task_type = "sales_ops_analysis"
            needs_tools = ["marketing_channels"]
            risk_level = "medium"
        elif any(keyword in normalized for keyword in ["会议纪要", "纪要", "待办"]):
            task_type = "meeting_minutes"
            needs_tools = []
            risk_level = "low"

        return {
            "task_type": task_type,
            "output_format": output_format,
            "requires_retrieval": True,
            "requires_tools": bool(needs_tools),
            "required_tools": needs_tools,
            "risk_level": risk_level,
            "requires_human_approval": risk_level in {"medium", "high"},
            "sensitive_data_possible": task_type in {"customer_renewal_risk", "sales_ops_analysis"},
            "language": "zh-CN" if any("\u4e00" <= char <= "\u9fff" for char in prompt) else "en",
        }
