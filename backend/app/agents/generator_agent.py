from __future__ import annotations

from typing import Any
from app.agents.llm_client import LlmClient
from app.agents.state import AgentState
from app.core.json_utils import dumps


class GeneratorAgent:
    def __init__(self) -> None:
        self.llm = LlmClient()

    def run(self, state: AgentState) -> dict[str, Any]:
        llm_markdown = self._try_llm_generation(state)
        if llm_markdown:
            output = {
                "title": self._title_for(state),
                "markdown": llm_markdown,
                "citations": self._collect_citations(state),
                "action_items": self._default_action_items(state),
            }
            state.output = output
            return output

        task_type = state.intent.get("task_type")
        if task_type == "customer_renewal_risk":
            output = self._customer_renewal_report(state)
        elif task_type == "project_weekly_report":
            output = self._project_weekly_report(state)
        elif task_type == "user_feedback_analysis":
            output = self._feedback_report(state)
        elif task_type == "sales_ops_analysis":
            output = self._sales_ops_report(state)
        else:
            output = self._general_report(state)
        state.output = output
        return output

    def _try_llm_generation(self, state: AgentState) -> str:
        system = (
            "你是企业多 Agent 工作流系统里的分析生成 Agent。"
            "必须基于给定检索上下文和工具结果输出结构化中文报告，"
            "不要编造来源。每个关键事实尽量标注 citation_id。"
        )
        user = dumps(
            {
                "prompt": state.prompt,
                "intent": state.intent,
                "plan": state.plan,
                "retrieval_results": [
                    {k: v for k, v in item.items() if k in {"citation_id", "document_title", "snippet", "score"}}
                    for item in state.retrieval_results
                ],
                "tool_results": state.tool_results,
            }
        )
        text = self.llm.generate(system=system, user=user)
        if text.startswith("[LLM 调用失败"):
            return ""
        return text.strip()

    def _title_for(self, state: AgentState) -> str:
        mapping = {
            "customer_renewal_risk": "客户续约风险分析",
            "project_weekly_report": "项目周报",
            "user_feedback_analysis": "用户反馈分析",
            "sales_ops_analysis": "销售运营复盘",
        }
        return mapping.get(state.intent.get("task_type"), "企业业务分析报告")

    def _collect_citations(self, state: AgentState) -> list[dict[str, str]]:
        return [
            {
                "citation_id": item["citation_id"],
                "document_title": item["document_title"],
                "snippet": item["snippet"],
            }
            for item in state.retrieval_results
        ]

    def _default_action_items(self, state: AgentState) -> list[dict[str, str]]:
        task_type = state.intent.get("task_type")
        if task_type == "customer_renewal_risk":
            return [
                {"owner": "销售负责人", "action": "确认客户关键决策人和预算周期", "due": "T+1"},
                {"owner": "客户成功", "action": "整理未关闭工单解决方案和时间表", "due": "T+2"},
            ]
        if task_type == "project_weekly_report":
            return [
                {"owner": "项目经理", "action": "确认阻塞事项责任人", "due": "本周五"},
            ]
        return [{"owner": "业务负责人", "action": "确认报告结论并决定下一步动作", "due": "T+1"}]

    def _customer_renewal_report(self, state: AgentState) -> dict[str, Any]:
        tools = state.tool_results
        crm = tools.get("crm", {})
        tickets = tools.get("tickets", {})
        usage = tools.get("usage", {})
        payments = tools.get("payments", {})
        customer_name = tools.get("customer_name", crm.get("name", "目标客户"))

        health_score = crm.get("health_score", 70)
        active_delta = usage.get("active_user_delta_pct", 0)
        session_delta = usage.get("session_delta_pct", 0)
        open_tickets = tickets.get("open_tickets", 0)
        overdue = payments.get("max_days_overdue", 0)

        risk_score = 0
        risk_reasons = []
        if health_score < 65:
            risk_score += 30
            risk_reasons.append(f"健康分为 {health_score}，低于安全线 65。")
        if active_delta < -15:
            risk_score += 25
            risk_reasons.append(f"活跃用户较周期初下降 {abs(active_delta)}%。")
        if session_delta < -20:
            risk_score += 20
            risk_reasons.append(f"周会话量下降 {abs(session_delta)}%，可能说明使用粘性减弱。")
        if open_tickets > 0:
            risk_score += 15
            risk_reasons.append(f"仍有 {open_tickets} 个未关闭工单。")
        if overdue > 0:
            risk_score += 15
            risk_reasons.append(f"存在最长 {overdue} 天逾期或待付款记录。")

        if risk_score >= 70:
            risk_level = "高"
        elif risk_score >= 40:
            risk_level = "中"
        else:
            risk_level = "低"

        citation_refs = ", ".join(item["citation_id"] for item in state.retrieval_results[:3]) or "无检索引用"
        risk_bullets = "\n".join(f"- {item}" for item in risk_reasons) or "- 暂未发现显著续约风险。"
        usage_latest = usage.get("latest", {})
        markdown = f"""# {customer_name} 续约风险分析与销售会议材料

## 1. 客户概览
- 行业：{crm.get('industry', '未知')}
- 负责人：{crm.get('owner', '未知')}
- 合同到期日：{crm.get('contract_end_date', '未知')}
- 当前续约阶段：{crm.get('renewal_stage', '未知')}
- ARR：{crm.get('arr', '未知')}
- 健康分：{health_score}

## 2. 续约风险等级
**风险等级：{risk_level}**  
综合风险分：{risk_score}/100

## 3. 主要风险原因
{risk_bullets}

## 4. 数据依据
- 工单：总数 {tickets.get('total_tickets', 0)}，未关闭 {open_tickets}，严重度分布 {tickets.get('severity_counts', {})}
- 使用：最近周期活跃用户 {usage_latest.get('active_users', '未知')}，周会话 {usage_latest.get('weekly_sessions', '未知')}，核心功能使用率 {usage_latest.get('core_feature_usage', '未知')}
- 回款：待付款金额 {payments.get('pending_amount', 0)}，最长逾期 {overdue} 天
- 文档引用：{citation_refs}

## 5. 建议沟通话术
1. 先承认客户近期反馈：重点回应稳定性、响应速度或 ROI 证明。
2. 用业务价值复盘替代单纯价格讨论：展示上线前后效率、使用深度和关键团队价值。
3. 给出明确补救计划：未关闭工单需承诺负责人、时间表和验收方式。
4. 设计续约让步边界：优先用服务包、培训、成功计划替代直接降价。

## 6. 下一步行动
- 销售负责人：会前确认关键决策人与预算审批路径。
- 客户成功：准备未关闭工单解决方案和产品使用提升计划。
- 售前/产品：补充 ROI 案例、稳定性改进说明和路线图。
- 管理者：确认可接受的商业让步区间。

## 7. 需要人工确认
- 是否允许在客户会议中披露具体使用下降比例。
- 是否需要法务/财务确认逾期付款表述。
- 是否存在未同步到 CRM 的线下沟通信息。
"""
        return {
            "title": f"{customer_name} 续约风险分析",
            "risk_level": risk_level,
            "risk_score": risk_score,
            "markdown": markdown,
            "citations": self._collect_citations(state),
            "action_items": self._default_action_items(state),
        }

    def _project_weekly_report(self, state: AgentState) -> dict[str, Any]:
        project = state.tool_results.get("project_status", {})
        name = state.tool_results.get("project_name", project.get("name", "目标项目"))
        status_map = {"green": "正常", "yellow": "有风险", "red": "高风险"}
        citations = ", ".join(item["citation_id"] for item in state.retrieval_results[:3]) or "无检索引用"
        risks = "\n".join(f"- {risk}" for risk in project.get("risks", [])) or "- 暂无重大风险。"
        plan = "\n".join(f"- {item}" for item in project.get("next_week_plan", [])) or "- 待项目经理确认。"
        markdown = f"""# {name} 项目周报

## 1. 本周整体状态
- 项目状态：{status_map.get(project.get('status'), project.get('status', '未知'))}
- 负责人：{project.get('owner', '未知')}
- 整体进度：{round(project.get('progress', 0) * 100, 1)}%
- 已完成任务：{project.get('completed_tasks', 0)}
- 未完成任务：{project.get('open_tasks', 0)}
- 阻塞任务：{project.get('blocked_tasks', 0)}

## 2. 关键进展
- 已完成核心任务推进，当前进入联调、验收或灰度准备阶段。
- 可引用材料：{citations}

## 3. 风险与阻塞
{risks}

## 4. 下周计划
{plan}

## 5. 需要管理层协调
- 对阻塞任务设置明确 owner 和截止时间。
- 对外部依赖建立日更跟踪机制。
- 对延期风险准备降级方案或范围调整方案。
"""
        return {
            "title": f"{name} 项目周报",
            "markdown": markdown,
            "citations": self._collect_citations(state),
            "action_items": self._default_action_items(state),
        }

    def _feedback_report(self, state: AgentState) -> dict[str, Any]:
        feedback = state.tool_results.get("feedback", {})
        topics = feedback.get("top_topics", [])[:5]
        topic_lines = "\n".join(f"- {item['topic']}：{item['count']} 次" for item in topics) or "- 暂无反馈数据。"
        citations = ", ".join(item["citation_id"] for item in state.retrieval_results[:3]) or "无检索引用"
        markdown = f"""# 最近 30 天用户反馈分析

## 1. 反馈概览
- 负向反馈总量：{feedback.get('negative_total', 0)}
- 正向反馈总量：{feedback.get('positive_total', 0)}
- 文档引用：{citations}

## 2. 高频主题
{topic_lines}

## 3. 产品改进建议
1. 报表导出与仪表盘加载：优先排查慢查询、异步导出和缓存策略。
2. 权限配置复杂：提供角色模板、配置向导和变更预览。
3. API 限额：在控制台增加额度可视化、预警和升级入口。

## 4. 优先级建议
- P0：影响企业版高频工作流的性能问题。
- P1：权限配置复杂和 API 额度透明度。
- P2：体验优化、文档和提示语增强。

## 5. 验证指标
- 报表导出 P95 时延。
- 权限配置平均完成时间。
- API 限额相关工单数量。
- 企业版 NPS / 续约健康分变化。
"""
        return {
            "title": "用户反馈与产品改进建议",
            "markdown": markdown,
            "citations": self._collect_citations(state),
            "action_items": [
                {"owner": "产品经理", "action": "确认 P0/P1 需求进入最近迭代", "due": "T+2"},
                {"owner": "数据团队", "action": "补充性能指标基线", "due": "T+3"},
            ],
        }

    def _sales_ops_report(self, state: AgentState) -> dict[str, Any]:
        channels = state.tool_results.get("marketing_channels", [])
        lines = []
        best = None
        for item in channels:
            if best is None or item["lead_to_won_rate"] > best["lead_to_won_rate"]:
                best = item
            lines.append(
                f"- {item['channel']}：线索 {item['leads']}，赢单 {item['won']}，线索到赢单转化率 {item['lead_to_won_rate'] * 100:.2f}%"
            )
        citations = ", ".join(item["citation_id"] for item in state.retrieval_results[:3]) or "无检索引用"
        markdown = f"""# 销售运营渠道转化复盘

## 1. 渠道表现
{chr(10).join(lines) if lines else '- 暂无渠道数据。'}

## 2. 关键发现
- 当前最高线索到赢单转化渠道：{best['channel'] if best else '未知'}。
- 线下活动和合作伙伴通常线索量较低，但 SQL 和赢单质量更高。
- 官网自然流量适合规模化获客，但需要优化 MQL 到 SQL 的培育链路。
- 文档引用：{citations}

## 3. 建议动作
1. 保持官网自然流量投入，但加强行业案例、试用转化和销售触达 SLA。
2. 提高线下活动预算占比，用于高客单价行业客户。
3. 与合作伙伴建立联合线索评分机制，减少低意向线索进入销售队列。
4. 对内容白皮书线索增加自动化培育和二次触达。

## 4. 下月跟踪指标
- Lead → MQL 转化率
- MQL → SQL 转化率
- SQL → Won 转化率
- CAC、回款周期和客单价
"""
        return {
            "title": "销售运营渠道复盘",
            "markdown": markdown,
            "citations": self._collect_citations(state),
            "action_items": [
                {"owner": "市场运营", "action": "调整线下活动和合作伙伴预算假设", "due": "T+3"},
                {"owner": "销售运营", "action": "建立渠道 SLA 看板", "due": "T+5"},
            ],
        }

    def _general_report(self, state: AgentState) -> dict[str, Any]:
        citations = ", ".join(item["citation_id"] for item in state.retrieval_results[:5]) or "无检索引用"
        snippets = "\n".join(f"- [{item['citation_id']}] {item['snippet']}" for item in state.retrieval_results[:5])
        markdown = f"""# 企业业务分析报告

## 1. 任务目标
{state.prompt}

## 2. 检索到的关键资料
{snippets or '- 暂未检索到相关资料。'}

## 3. 初步结论
- 当前结果基于已接入知识库和工具返回数据生成。
- 关键事实需要人工确认后再对外发送。
- 引用来源：{citations}

## 4. 建议下一步
- 补充更多业务系统数据。
- 明确负责人和截止时间。
- 由审查 Agent 通过后再自动发送或写回系统。
"""
        return {
            "title": "企业业务分析报告",
            "markdown": markdown,
            "citations": self._collect_citations(state),
            "action_items": self._default_action_items(state),
        }
