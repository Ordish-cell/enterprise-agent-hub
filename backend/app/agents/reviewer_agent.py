import re
from typing import Any
from app.agents.state import AgentState
from app.core.security import detect_sensitive_text, redact_sensitive_text


class ReviewAgent:
    """Checks factual grounding, numeric consistency, sensitive data and approval needs."""

    NUMERIC_RE = re.compile(r"(?<![A-Za-z0-9_])\d+(?:\.\d+)?%?(?![A-Za-z0-9_])")

    def run(self, state: AgentState) -> dict[str, Any]:
        markdown = state.output.get("markdown", "")
        citations = state.output.get("citations", [])
        issues: list[dict[str, str]] = []
        warnings: list[dict[str, str]] = []

        if not citations:
            issues.append({"code": "NO_CITATIONS", "message": "输出没有引用任何知识库来源。"})
        else:
            citation_ids = {item.get("citation_id") for item in citations}
            mentioned = {cid for cid in citation_ids if cid and cid in markdown}
            if not mentioned:
                warnings.append({"code": "CITATIONS_NOT_INLINE", "message": "报告含引用列表，但正文中较少内联引用 citation_id。"})

        sensitive_findings = detect_sensitive_text(markdown)
        if sensitive_findings:
            issues.append({"code": "SENSITIVE_TEXT", "message": "输出中包含疑似敏感信息，已生成脱敏版本。"})

        if state.intent.get("requires_tools") and not state.tool_results.get("executed_tools"):
            issues.append({"code": "MISSING_TOOL_EXECUTION", "message": "该任务需要工具调用，但未发现工具执行记录。"})

        if state.intent.get("task_type") == "customer_renewal_risk":
            self._check_customer_report(state, warnings)

        if len(markdown) < 200:
            warnings.append({"code": "SHORT_OUTPUT", "message": "输出较短，可能缺少背景、依据、风险或行动项。"})

        approved = not issues
        redacted_markdown = redact_sensitive_text(markdown)
        review = {
            "approved_by_review_agent": approved,
            "requires_human_approval": state.intent.get("requires_human_approval", True),
            "issues": issues,
            "warnings": warnings,
            "sensitive_findings_count": len(sensitive_findings),
            "redacted_markdown": redacted_markdown,
            "checks": {
                "citation_check": "pass" if citations else "fail",
                "tool_execution_check": "pass" if (not state.intent.get("requires_tools") or state.tool_results.get("executed_tools")) else "fail",
                "sensitive_info_check": "pass" if not sensitive_findings else "fail",
                "human_approval_required": state.intent.get("requires_human_approval", True),
            },
        }
        state.review = review
        return review

    def _check_customer_report(self, state: AgentState, warnings: list[dict[str, str]]) -> None:
        markdown = state.output.get("markdown", "")
        crm = state.tool_results.get("crm", {})
        usage = state.tool_results.get("usage", {})
        tickets = state.tool_results.get("tickets", {})
        payments = state.tool_results.get("payments", {})

        expected_values = [
            crm.get("health_score"),
            tickets.get("open_tickets"),
            usage.get("latest", {}).get("active_users"),
            payments.get("max_days_overdue"),
        ]
        missing_values = [str(value) for value in expected_values if value is not None and str(value) not in markdown]
        if missing_values:
            warnings.append(
                {
                    "code": "NUMBERS_NOT_EXPLICITLY_SHOWN",
                    "message": "部分工具返回关键数字没有出现在正文中: " + ", ".join(missing_values),
                }
            )
