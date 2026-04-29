from sqlalchemy.orm import Session
from app.agents.state import AgentState
from app.core.config import get_settings
from app.rag.retriever import search_knowledge


class KnowledgeRetrievalAgent:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def run(self, state: AgentState) -> list[dict]:
        query = self._build_query(state)
        results = search_knowledge(
            self.db,
            query=query,
            user=state.user,
            top_k=self.settings.default_top_k,
        )
        state.retrieval_results = results
        return results

    def _build_query(self, state: AgentState) -> str:
        task_type = state.intent.get("task_type", "")
        additions = {
            "customer_renewal_risk": "客户 续约 风险 沟通 会议 工单 使用 回款 投诉 QBR",
            "project_weekly_report": "项目 周报 进展 风险 下周计划 会议纪要 阻塞",
            "user_feedback_analysis": "用户反馈 产品改进 需求 优先级 投诉 体验",
            "sales_ops_analysis": "线索 转化率 渠道 销售 复盘 MQL SQL 赢单",
            "meeting_minutes": "会议纪要 决策 待办 负责人 截止时间",
        }
        return f"{state.prompt}\n{additions.get(task_type, '')}"
