# 个人自研全链路智能任务 Agent 工作台（云端部署 MVP）

这是一个可一键部署的多 Agent 任务工作台：支持 **规划→检索(RAG)→执行→复盘记忆** 的长链路闭环，提供 Web UI + REST API，并内置任务模板与可回放的执行日志。

## 功能概览
- **多 Agent 协作**：规划 Agent / 检索 Agent / 执行 Agent / 复盘记忆 Agent
- **长任务编排**：任务拆解、分步执行、阶段产物回写、可回溯事件流
- **工具调用**：联网抓取、文件上传解析、仓库导入（占位接口，便于扩展）
- **RAG 私有知识库**：上传/抓取/同步（MVP 先实现上传+抓取；同步留好接口）
- **长期记忆**：对话与任务复盘沉淀为可检索记忆（DB + 向量）
- **任务模板**：一键复用复杂流程

## 快速开始（Docker Compose）
1. 复制环境变量示例：

```bash
cp .env.example .env
```

2. 启动：

```bash
docker compose up --build
```

3. 访问：
- Web UI：`http://localhost:5173`
- API 文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/api/health`

## 知识库导入（Mixed 来源）
- **上传文件入库**：`POST /api/kb/ingest/upload`（可在 Swagger `docs` 直接测试）
- **抓取网页入库**：UI 的“知识库-抓取网页入库”
- **同步目录入库**：`POST /api/kb/ingest/sync`，默认已挂载可持久化目录到容器内：`/data/kb-sync`
  - 把资料文件放入该目录后调用 sync 接口即可增量索引

## 开发方式（可选）
### 后端
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端
```bash
cd frontend
npm i
npm run dev -- --host 0.0.0.0 --port 5173
```

## 目录结构
- `backend/`：FastAPI + Celery + Postgres/pgvector
- `frontend/`：React 工作台 UI
- `docker-compose.yml`：一键启动（前端/后端/redis/postgres）

## 说明
- 为保证开箱即用，本项目提供 **可插拔 LLM Provider**，默认带 OpenAI-compatible 适配器；你只需要在 `.env` 填入 `LLM_BASE_URL / LLM_API_KEY / LLM_MODEL` 即可切换到你实际平台。
- 如果你暂时不配置大模型，本项目也会用 **开发用的 mock LLM/embedding** 让流程能跑通（用于联调 UI/编排/RAG 管道）。生产使用请务必配置真实 provider。
