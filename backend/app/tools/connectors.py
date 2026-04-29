import json
from pathlib import Path
from statistics import mean
from typing import Any

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_enterprise_data.json"


def load_sample_data() -> dict[str, Any]:
    with DATA_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


class SampleEnterpriseDataStore:
    """A demo connector layer that can be replaced by real CRM / ticket / BI APIs."""

    def __init__(self) -> None:
        self.data = load_sample_data()

    def list_customers(self) -> list[str]:
        return [item["name"] for item in self.data.get("customers", [])]

    def get_customer(self, customer_name: str) -> dict[str, Any] | None:
        for item in self.data.get("customers", []):
            if item["name"].lower() == customer_name.lower():
                return item
        return None

    def find_customer_in_text(self, text: str) -> str | None:
        for name in self.list_customers():
            if name in text:
                return name
        # Common shorthand in Chinese enterprise demos.
        if "a客户" in text.replace(" ", "").lower() or "a 客户" in text.lower():
            return "A 客户"
        if "b客户" in text.replace(" ", "").lower() or "b 客户" in text.lower():
            return "B 客户"
        return None

    def get_ticket_stats(self, customer_name: str) -> dict[str, Any]:
        tickets = [item for item in self.data.get("tickets", []) if item["customer"] == customer_name]
        severity_counts: dict[str, int] = {}
        open_count = 0
        for ticket in tickets:
            severity_counts[ticket["severity"]] = severity_counts.get(ticket["severity"], 0) + 1
            if ticket["status"] != "closed":
                open_count += 1
        return {
            "customer": customer_name,
            "total_tickets": len(tickets),
            "open_tickets": open_count,
            "severity_counts": severity_counts,
            "recent_tickets": tickets[-5:],
        }

    def get_usage_metrics(self, customer_name: str) -> dict[str, Any]:
        metrics = [item for item in self.data.get("usage_metrics", []) if item["customer"] == customer_name]
        if not metrics:
            return {"customer": customer_name, "series": []}
        latest = metrics[-1]
        first = metrics[0]
        active_user_delta_pct = round(
            (latest["active_users"] - first["active_users"]) / max(first["active_users"], 1) * 100,
            1,
        )
        session_delta_pct = round(
            (latest["weekly_sessions"] - first["weekly_sessions"]) / max(first["weekly_sessions"], 1) * 100,
            1,
        )
        return {
            "customer": customer_name,
            "series": metrics,
            "latest": latest,
            "active_user_delta_pct": active_user_delta_pct,
            "session_delta_pct": session_delta_pct,
            "avg_core_feature_usage": round(mean(item["core_feature_usage"] for item in metrics), 3),
        }

    def get_payment_status(self, customer_name: str) -> dict[str, Any]:
        payments = [item for item in self.data.get("payments", []) if item["customer"] == customer_name]
        overdue = [item for item in payments if item.get("days_overdue", 0) > 0]
        return {
            "customer": customer_name,
            "payments": payments,
            "overdue_count": len(overdue),
            "max_days_overdue": max([item.get("days_overdue", 0) for item in payments] or [0]),
            "pending_amount": sum(item["amount"] for item in payments if item["status"] != "paid"),
        }

    def list_projects(self) -> list[str]:
        return [item["name"] for item in self.data.get("projects", [])]

    def find_project_in_text(self, text: str) -> str | None:
        for name in self.list_projects():
            if name in text:
                return name
        if "crm" in text.lower() or "crm升级" in text.lower():
            return "CRM升级项目"
        return None

    def get_project_status(self, project_name: str) -> dict[str, Any] | None:
        for item in self.data.get("projects", []):
            if item["name"].lower() == project_name.lower():
                return item
        return None

    def get_marketing_channel_metrics(self) -> list[dict[str, Any]]:
        output = []
        for item in self.data.get("marketing_channels", []):
            leads = max(item["leads"], 1)
            mql = max(item["mql"], 1)
            sql = max(item["sql"], 1)
            output.append(
                {
                    **item,
                    "lead_to_mql_rate": round(item["mql"] / leads, 4),
                    "mql_to_sql_rate": round(item["sql"] / mql, 4),
                    "sql_to_won_rate": round(item["won"] / sql, 4),
                    "lead_to_won_rate": round(item["won"] / leads, 4),
                }
            )
        return output

    def get_user_feedback_summary(self) -> dict[str, Any]:
        feedback = self.data.get("user_feedback", [])
        by_topic: dict[str, int] = {}
        negative_total = 0
        positive_total = 0
        for item in feedback:
            by_topic[item["topic"]] = by_topic.get(item["topic"], 0) + item["count"]
            if item["sentiment"] == "negative":
                negative_total += item["count"]
            if item["sentiment"] == "positive":
                positive_total += item["count"]
        top_topics = sorted(by_topic.items(), key=lambda pair: pair[1], reverse=True)
        return {
            "items": feedback,
            "top_topics": [{"topic": topic, "count": count} for topic, count in top_topics],
            "negative_total": negative_total,
            "positive_total": positive_total,
        }
