from typing import Any
from app.agents.state import AgentState
from app.tools.connectors import SampleEnterpriseDataStore


class ToolExecutorAgent:
    def __init__(self) -> None:
        self.store = SampleEnterpriseDataStore()

    def run(self, state: AgentState) -> dict[str, Any]:
        task_type = state.intent.get("task_type")
        prompt = state.prompt
        results: dict[str, Any] = {"executed_tools": []}

        if task_type == "customer_renewal_risk":
            customer_name = self.store.find_customer_in_text(prompt) or "A 客户"
            customer = self.store.get_customer(customer_name)
            results["customer_name"] = customer_name
            results["crm"] = customer or {}
            results["tickets"] = self.store.get_ticket_stats(customer_name)
            results["usage"] = self.store.get_usage_metrics(customer_name)
            results["payments"] = self.store.get_payment_status(customer_name)
            results["executed_tools"] = ["crm.get_customer", "ticket.stats", "usage.metrics", "payment.status"]

        elif task_type == "project_weekly_report":
            project_name = self.store.find_project_in_text(prompt) or "CRM升级项目"
            results["project_name"] = project_name
            results["project_status"] = self.store.get_project_status(project_name) or {}
            results["executed_tools"] = ["project.status"]

        elif task_type == "user_feedback_analysis":
            results["feedback"] = self.store.get_user_feedback_summary()
            results["executed_tools"] = ["feedback.summary"]

        elif task_type == "sales_ops_analysis":
            results["marketing_channels"] = self.store.get_marketing_channel_metrics()
            results["executed_tools"] = ["marketing.channel_metrics"]

        state.tool_results = results
        return results
