from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.api.deps import get_request_user
from app.api.schemas import DocumentCreateRequest
from app.core.permissions import RequestUser, can_access_department
from app.db.models import Document
from app.db.repositories import create_audit_log, document_to_dict
from app.db.session import get_db
from app.rag.document_parser import parse_text_file
from app.rag.indexer import add_document

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("")
def list_documents(
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    documents = db.query(Document).order_by(Document.created_at.desc()).limit(100).all()
    return {
        "items": [document_to_dict(doc) for doc in documents if can_access_department(user, doc.department)]
    }


@router.post("/create")
def create_document(
    request: DocumentCreateRequest,
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    document = add_document(
        db,
        title=request.title,
        content=request.content,
        department=request.department,
        source_type=request.source_type,
        metadata=request.metadata,
    )
    create_audit_log(
        db,
        actor=user.user_id,
        action="document.create",
        entity_type="document",
        entity_id=document.id,
        detail={"title": document.title, "department": document.department},
    )
    return {"document": document_to_dict(document)}


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    department: str = Form(default="public"),
    source_type: str = Form(default="upload"),
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    content = parse_text_file(file.filename or "upload.txt", raw)
    if not content.strip():
        raise HTTPException(status_code=400, detail="No text could be parsed from the file")
    document = add_document(
        db,
        title=file.filename or "uploaded_document",
        content=content,
        department=department,
        source_type=source_type,
        metadata={"filename": file.filename, "content_type": file.content_type},
    )
    create_audit_log(
        db,
        actor=user.user_id,
        action="document.upload",
        entity_type="document",
        entity_id=document.id,
        detail={"filename": file.filename, "department": department},
    )
    return {"document": document_to_dict(document)}


@router.post("/seed")
def seed_documents(
    db: Session = Depends(get_db),
    user: RequestUser = Depends(get_request_user),
):
    docs = seed_demo_documents(db)
    create_audit_log(
        db,
        actor=user.user_id,
        action="document.seed",
        entity_type="document",
        entity_id="batch",
        detail={"count": len(docs)},
    )
    return {"items": [document_to_dict(doc) for doc in docs]}


def seed_demo_documents(db: Session) -> list[Document]:
    samples = [
        {
            "title": "A 客户 QBR 会议纪要 2026-04",
            "department": "sales",
            "source_type": "meeting_note",
            "content": """
A 客户 QBR 会议纪要。客户反馈 3 月以来报表导出速度下降，接口同步延迟影响数据运营团队日常工作。
王总关注续约时的 ROI 证明，希望看到过去半年效率提升和故障处理改善计划。
赵经理提到一线团队对高级报表使用减少，主要因为导出失败和权限配置复杂。
客户希望在下次销售会议前拿到稳定性改进时间表、未关闭工单处理计划和续约方案。
""".strip(),
        },
        {
            "title": "A 客户售后风险记录",
            "department": "sales",
            "source_type": "support_note",
            "content": """
A 客户近期存在三个售后关注点：接口同步延迟、报表导出偶发失败、权限配置咨询。
其中报表导出失败仍未完全关闭，客户成功建议安排技术支持参与续约前会议。
如果未在两周内完成修复，客户可能要求服务补偿或缩短续约周期。
""".strip(),
        },
        {
            "title": "CRM升级项目本周站会纪要",
            "department": "pm",
            "source_type": "meeting_note",
            "content": """
CRM升级项目本周完成客户主数据字段映射、线索分配规则配置和销售看板初版验收。
当前风险集中在历史数据清洗延期、销售一线培训资源不足、API 联调窗口较紧。
项目经理建议下周优先完成权限模型验收、华东销售团队培训和数据迁移回滚预案。
""".strip(),
        },
        {
            "title": "销售渠道复盘模板",
            "department": "sales",
            "source_type": "template",
            "content": """
销售运营复盘需要包含渠道线索量、MQL、SQL、赢单数、转化率、预算建议和下月动作。
分析时要区分规模化获客渠道与高质量获客渠道，避免只看线索数量。
建议同时跟踪 CAC、回款周期、客单价和销售触达 SLA。
""".strip(),
        },
        {
            "title": "产品反馈优先级规则",
            "department": "product",
            "source_type": "sop",
            "content": """
产品反馈优先级按照影响客户层级、频次、是否阻塞核心流程、是否影响续约进行判断。
企业版高频工作流性能问题一般归为 P0 或 P1；体验优化和文档提示一般为 P2。
每个改进项需要绑定验证指标，例如 P95 时延、工单量、配置完成时间和 NPS。
""".strip(),
        },
        {
            "title": "企业 AI 结果审查规范",
            "department": "public",
            "source_type": "policy",
            "content": """
所有面向客户或管理层的 AI 生成结果必须经过审查：关键事实必须有来源，数字必须能追溯到系统数据，
不得输出身份证号、手机号、私人邮箱、银行卡等敏感信息。高风险客户沟通、价格让步、合同条款和付款信息必须人工确认。
""".strip(),
        },
    ]
    created: list[Document] = []
    existing_titles = {title for (title,) in db.query(Document.title).all()}
    for sample in samples:
        if sample["title"] in existing_titles:
            continue
        created.append(
            add_document(
                db,
                title=sample["title"],
                content=sample["content"],
                department=sample["department"],
                source_type=sample["source_type"],
                metadata={"seed": True},
            )
        )
    return created
