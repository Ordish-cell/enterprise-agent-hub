from fastapi import Header
from app.core.permissions import RequestUser


def get_request_user(
    x_user_id: str | None = Header(default="demo-user"),
    x_user_role: str | None = Header(default="manager"),
    x_department: str | None = Header(default="sales"),
) -> RequestUser:
    return RequestUser(
        user_id=x_user_id or "demo-user",
        role=x_user_role or "manager",
        department=x_department or "sales",
    )
