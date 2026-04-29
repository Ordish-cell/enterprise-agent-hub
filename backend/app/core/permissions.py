from dataclasses import dataclass


@dataclass
class RequestUser:
    user_id: str = "demo-user"
    role: str = "manager"
    department: str = "sales"

    @property
    def is_admin(self) -> bool:
        return self.role.lower() in {"admin", "owner", "security"}


def can_access_department(user: RequestUser, doc_department: str | None) -> bool:
    if user.is_admin:
        return True
    if not doc_department:
        return True
    normalized = doc_department.lower().strip()
    return normalized in {"public", "all", user.department.lower().strip()}


def should_redact_field(user: RequestUser, field_name: str) -> bool:
    sensitive_fields = {"phone", "email", "id_card", "bank_account", "contract_amount"}
    if user.is_admin:
        return False
    return field_name in sensitive_fields
