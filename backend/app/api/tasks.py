from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.agents.orchestrator import WorkflowOrchestrator
from app.api.deps import get_request_user
from app.api.schemas import ApproveRequest, RejectRequest, RunTaskRequest, RunTaskResponse
from app.core.json_utils import dumps, loads
from app.core.permissions import RequestUser
from app.db.models import TaskRun
from app.db.repositories import create_audit_log, task_to_dict
from app.db.session import get_db

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("/run", response_model=RunTaskResponse)
def run_task(
    request: RunTaskRequest,
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    orchestrator = WorkflowOrchestrator(db)
    task = orchestrator.run(request.prompt, user)
    return {"task": task}


@router.get("")
def list_tasks(db: Session = Depends(get_db)):
    tasks = db.query(TaskRun).order_by(TaskRun.created_at.desc()).limit(50).all()
    return {"items": [task_to_dict(task) for task in tasks]}


@router.get("/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(TaskRun).filter(TaskRun.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task": task_to_dict(task)}


@router.post("/{task_id}/approve")
def approve_task(
    task_id: int,
    request: ApproveRequest,
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    task = db.query(TaskRun).filter(TaskRun.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status not in {"pending_human_approval", "needs_revision", "approved"}:
        raise HTTPException(status_code=400, detail=f"Cannot approve task in status {task.status}")

    output = loads(task.output_json, {})
    review = loads(task.review_json, {})
    simulated_actions = _simulate_post_approval_actions(task, output)
    review["human_approval"] = {
        "approved_by": user.user_id,
        "comment": request.comment,
        "simulated_actions": simulated_actions,
    }
    task.status = "approved"
    task.review_json = dumps(review)
    db.add(task)
    db.commit()
    db.refresh(task)
    create_audit_log(
        db,
        actor=user.user_id,
        action="task.approve",
        entity_type="task",
        entity_id=task.id,
        detail={"comment": request.comment, "simulated_actions": simulated_actions},
    )
    return {"task": task_to_dict(task)}


@router.post("/{task_id}/reject")
def reject_task(
    task_id: int,
    request: RejectRequest,
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    task = db.query(TaskRun).filter(TaskRun.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    review = loads(task.review_json, {})
    review["human_rejection"] = {"rejected_by": user.user_id, "reason": request.reason}
    task.status = "rejected"
    task.review_json = dumps(review)
    db.add(task)
    db.commit()
    db.refresh(task)
    create_audit_log(
        db,
        actor=user.user_id,
        action="task.reject",
        entity_type="task",
        entity_id=task.id,
        detail={"reason": request.reason},
    )
    return {"task": task_to_dict(task)}


def _simulate_post_approval_actions(task: TaskRun, output: dict) -> list[dict]:
    title = output.get("title", "Agent 工作流结果")
    if task.task_type == "customer_renewal_risk":
        return [
            {"system": "CRM", "action": "create_follow_up_record", "title": title},
            {"system": "Calendar", "action": "create_sales_meeting_agenda", "title": title},
            {"system": "Email", "action": "draft_customer_email", "title": title},
        ]
    if task.task_type == "project_weekly_report":
        return [
            {"system": "Feishu Docs", "action": "write_weekly_report", "title": title},
            {"system": "Project Tool", "action": "create_risk_tasks", "title": title},
        ]
    return [{"system": "Internal Workflow", "action": "archive_approved_result", "title": title}]
