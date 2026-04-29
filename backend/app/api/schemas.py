from pydantic import BaseModel, Field


class RunTaskRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=8000)


class RunTaskResponse(BaseModel):
    task: dict


class ApproveRequest(BaseModel):
    comment: str | None = None


class RejectRequest(BaseModel):
    reason: str = Field(..., min_length=2, max_length=1000)


class DocumentCreateRequest(BaseModel):
    title: str
    content: str
    department: str = "public"
    source_type: str = "manual"
    metadata: dict = Field(default_factory=dict)
