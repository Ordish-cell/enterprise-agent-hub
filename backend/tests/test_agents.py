from app.agents.intent_agent import IntentAgent
from app.agents.planner_agent import PlannerAgent


def test_customer_intent():
    prompt = "帮我分析 A 客户的续约风险"
    intent = IntentAgent().run(prompt)
    assert intent["task_type"] == "customer_renewal_risk"
    assert "crm" in intent["required_tools"]


def test_project_plan_contains_review():
    prompt = "生成 CRM升级项目周报"
    intent = IntentAgent().run(prompt)
    plan = PlannerAgent().run(prompt, intent)
    assert any(step["agent"] == "ReviewAgent" for step in plan)
