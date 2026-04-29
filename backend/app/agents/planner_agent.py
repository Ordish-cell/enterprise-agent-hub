from typing import Any


class PlannerAgent:
    """Turns an intent into deterministic, auditable workflow steps."""

    def run(self, prompt: str, intent: dict[str, Any]) -> list[dict[str, Any]]:
        task_type = intent.get("task_type")
        common_review = {
            "id": "review",
            "agent": "ReviewAgent",
            "action": "核对事实来源、数据计算、敏感信息、权限风险和遗漏项。",
        }

        plans: dict[str, list[dict[str, Any]]] = {
            "customer_renewal_risk": [
                {"id": "identify_customer", "agent": "IntentAgent", "action": "识别客户名称、输出目标和销售会议材料格式。"},
                {"id": "retrieve_context", "agent": "KnowledgeRetrievalAgent", "action": "检索客户历史沟通、会议纪要、QBR、续约策略和相关风险记录。"},
                {"id": "query_crm", "agent": "ToolExecutorAgent", "action": "查询客户基础信息、合同到期、负责人和续约阶段。"},
                {"id": "query_tickets", "agent": "ToolExecutorAgent", "action": "查询最近工单、投诉和未关闭问题。"},
                {"id": "query_usage", "agent": "ToolExecutorAgent", "action": "查询产品使用趋势和核心功能采用情况。"},
                {"id": "query_payment", "agent": "ToolExecutorAgent", "action": "查询回款状态、逾期和待付款情况。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成客户概览、风险等级、风险原因、数据依据、沟通话术和行动计划。"},
                common_review,
            ],
            "project_weekly_report": [
                {"id": "identify_project", "agent": "IntentAgent", "action": "识别项目名称、汇报周期和周报格式。"},
                {"id": "retrieve_context", "agent": "KnowledgeRetrievalAgent", "action": "检索本周会议纪要、历史周报、风险记录和负责人反馈。"},
                {"id": "query_project_status", "agent": "ToolExecutorAgent", "action": "查询项目进度、任务完成数、阻塞任务和下周计划。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成项目周报，包括进展、风险、阻塞项、下周计划和待确认事项。"},
                common_review,
            ],
            "user_feedback_analysis": [
                {"id": "retrieve_feedback_docs", "agent": "KnowledgeRetrievalAgent", "action": "检索用户反馈、客服纪要、产品需求和历史改进记录。"},
                {"id": "query_feedback", "agent": "ToolExecutorAgent", "action": "汇总最近反馈主题、情绪和出现次数。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成产品改进建议、影响范围、优先级和验证指标。"},
                common_review,
            ],
            "sales_ops_analysis": [
                {"id": "retrieve_sales_context", "agent": "KnowledgeRetrievalAgent", "action": "检索销售复盘、渠道策略和历史转化报告。"},
                {"id": "query_channels", "agent": "ToolExecutorAgent", "action": "查询不同渠道线索、MQL、SQL、赢单和转化率。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成渠道表现分析、瓶颈、预算建议和下月动作。"},
                common_review,
            ],
            "meeting_minutes": [
                {"id": "retrieve_meeting", "agent": "KnowledgeRetrievalAgent", "action": "检索会议材料、历史议题和相关项目背景。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成会议纪要、决策、待办、负责人和截止时间。"},
                common_review,
            ],
        }
        return plans.get(
            task_type,
            [
                {"id": "retrieve_context", "agent": "KnowledgeRetrievalAgent", "action": "检索相关企业资料和历史文档。"},
                {"id": "generate", "agent": "GeneratorAgent", "action": "生成结构化业务报告。"},
                common_review,
            ],
        )
