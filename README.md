# 企业多 Agent 工作流自动化中枢 MVP

这是一个面向企业内部知识管理、项目管理、客户管理和流程自动化的 **多 Agent 工作流中枢** 原型项目。它把自然语言目标转化为可执行任务，并完成：

- 意图识别
- 任务规划
- 企业知识库 RAG 检索
- 工具调用 / 业务系统模拟连接器
- 分析与结构化报告生成
- 审查 Agent 事实校验、风险检查、敏感信息检查
- 人工确认闭环
- 审计日志留痕

> 这个代码包是可运行 MVP。默认使用内置 Mock LLM 和样例业务数据，无需 API Key；配置 OpenAI API Key 后可以切换为真实大模型生成。

---

## 1. 快速启动

### 方式一：本地 Python 启动

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python scripts/seed_demo_data.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

浏览器打开：

```text
http://localhost:8000
```

### 方式二：Docker Compose

```bash
docker compose up --build
```

打开：

```text
http://localhost:8000
```

---

## 2. 推荐测试 Prompt

```text
帮我分析 A 客户的续约风险，并生成一份明天销售会议可以用的沟通材料。
```

```text
根据本周 CRM升级项目的任务进度、会议纪要和风险记录，生成项目周报。
```

```text
整理最近 30 天用户反馈，并输出产品改进建议和优先级。
```

```text
统计上个月不同渠道的线索转化率，并生成销售运营复盘。
```

---

## 3. 系统架构

```text
用户入口
  ↓
IntentAgent：识别任务类型、数据需求、输出格式、权限风险
  ↓
PlannerAgent：拆解任务步骤
  ↓
KnowledgeRetrievalAgent：RAG 检索企业知识库、会议纪要、历史文档
  ↓
ToolExecutorAgent：调用 CRM、工单、产品使用、回款、项目状态等工具
  ↓
GeneratorAgent：生成结构化报告 / 沟通材料 / 周报 / 行动计划
  ↓
ReviewAgent：事实来源、数据一致性、敏感信息、权限和风险审查
  ↓
Human Approval：人工确认、驳回、审批后执行后续动作
  ↓
AuditLog：审计留痕
```

---

## 4. 目录结构

```text
enterprise-agent-hub/
  README.md
  docker-compose.yml
  backend/
    Dockerfile
    requirements.txt
    .env.example
    app/
      main.py
      api/
      agents/
      core/
      db/
      rag/
      tools/
      static/
      data/
    scripts/
      seed_demo_data.py
    tests/
  examples/
```

---

## 5. API 概览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/api/tasks/run` | 创建并运行一个 Agent 工作流 |
| GET | `/api/tasks` | 查看任务列表 |
| GET | `/api/tasks/{task_id}` | 查看任务详情 |
| POST | `/api/tasks/{task_id}/approve` | 人工确认并执行后续动作 |
| POST | `/api/tasks/{task_id}/reject` | 驳回任务结果 |
| POST | `/api/documents/upload` | 上传企业文档进入知识库 |
| GET | `/api/documents` | 查看知识库文档 |
| POST | `/api/documents/seed` | 写入样例知识库 |
| GET | `/api/audit` | 查看审计日志 |

---

## 6. 使用真实 OpenAI 模型

编辑 `backend/.env`：

```env
USE_MOCK_LLM=false
OPENAI_API_KEY=sk-xxxx
OPENAI_MODEL=gpt-4.1-mini
```

然后重启服务。

> 真实企业环境建议替换为公司统一的模型网关，并增加 SSO、RBAC、密钥托管、数据脱敏和审计策略。

---

## 7. 如何接入真实企业系统

当前代码中的 `app/tools/connectors.py` 使用样例 JSON 模拟 CRM、工单、产品使用、回款和项目系统。你可以替换为真实 API：

```python
class CrmConnector:
    def get_customer(self, customer_name: str) -> dict:
        # TODO: call Salesforce / HubSpot / 纷享销客 / 销售易 / 自研 CRM
        ...
```

也可以在 `app/tools/mcp_registry.py` 中注册 MCP 工具，统一暴露给 ToolExecutorAgent。

---

## 8. 可扩展方向

- 接入飞书 / 企微机器人作为入口
- 接入 Elasticsearch / OpenSearch / Milvus / pgvector
- 引入 LangGraph / CrewAI / AutoGen 等 Agent 编排框架
- 建立自动评测集：召回准确率、事实一致性、任务完成率、审查通过率
- 加入企业权限系统：SSO、部门权限、字段级脱敏、审批流
- 对高风险操作启用管理员二次审批

---

## 9. 注意事项

这个项目适合申请表、Demo、技术验证和二次开发。生产部署前请补充：

1. 真实身份认证和权限控制
2. 密钥管理和审计合规
3. 数据库迁移工具，例如 Alembic
4. 稳定的向量数据库和文档解析流水线
5. 异步任务队列，例如 Celery / RQ / Temporal
6. 对所有工具调用增加超时、重试、幂等和风控策略
