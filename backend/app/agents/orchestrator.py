from sqlalchemy.orm import Session
from app.agents.generator_agent import GeneratorAgent
from app.agents.intent_agent import IntentAgent
from app.agents.knowledge_agent import KnowledgeRetrievalAgent
from app.agents.planner_agent import PlannerAgent
from app.agents.reviewer_agent import ReviewAgent
from app.agents.state import AgentState
from app.agents.tool_executor_agent import ToolExecutorAgent
from app.core.json_utils import dumps
from app.core.permissions import RequestUser
from app.db.models import TaskRun
from app.db.repositories import create_audit_log, task_to_dict


class WorkflowOrchestrator:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.intent_agent = IntentAgent()
        self.planner_agent = PlannerAgent()
        self.knowledge_agent = KnowledgeRetrievalAgent(db)
        self.tool_agent = ToolExecutorAgent()
        self.generator_agent = GeneratorAgent()
        self.review_agent = ReviewAgent()

    def run(self, prompt: str, user: RequestUser) -> dict:
        state = AgentState(prompt=prompt, user=user)
        state.intent = self.intent_agent.run(prompt)
        state.plan = self.planner_agent.run(prompt, state.intent)
        self.knowledge_agent.run(state)
        self.tool_agent.run(state)
        self.generator_agent.run(state)
        self.review_agent.run(state)

        status = "pending_human_approval"
        if not state.review.get("approved_by_review_agent"):
            status = "needs_revision"
        elif not state.review.get("requires_human_approval"):
            status = "approved"

        task = TaskRun(
            prompt=prompt,
            task_type=state.intent.get("task_type", "unknown"),
            status=status,
            intent_json=dumps(state.intent),
            plan_json=dumps(state.plan),
            retrieval_json=dumps(state.retrieval_results),
            tool_results_json=dumps(state.tool_results),
            output_json=dumps(state.output),
            review_json=dumps(state.review),
            created_by=user.user_id,
            department=user.department,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        create_audit_log(
            self.db,
            actor=user.user_id,
            action="task.run",
            entity_type="task",
            entity_id=task.id,
            detail={"task_type": task.task_type, "status": task.status},
        )
        return task_to_dict(task)
