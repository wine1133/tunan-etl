# 兔南研究台 · Deep Agents GraphRAG 知识库图谱深度研究平台

把设备手册、表格与图片变成**可检索、可追溯来源、可沿实体关系继续追问**的知识库。项目包含完整前端、FastAPI 后端、SQLite 业务数据库、NetworkX 图谱查询、混合检索、流式问答、以图搜图和后台专题研究 Agent。


## GitHub Pages 静态演示

公网静态版：**https://wine1133.github.io/tunan-graphrag/**

静态版不依赖后端或本机隧道，所有演示数据打包在 `frontend/src/lib/staticSnapshot.json`，问答、登录、图谱路径、上传资料和专题研究均在浏览器本地运行，状态保存在浏览器 `localStorage`。重新构建静态包：

```powershell
cd frontend
npm run build:github
```

产物位于 `frontend/dist/`，资源路径为 `/tunan-graphrag/`，使用 Hash Router，适配 GitHub Pages。

## 一键上网

Windows 双击：

```text
start-online.bat
```

或在 PowerShell 中执行：

```powershell
.\online.ps1
```

它会自动完成：创建 Python 环境 → 安装依赖 → 构建 Vue → 启动 FastAPI → 启动公网隧道守护进程 → 输出公网地址。默认先尝试 Cloudflare Quick Tunnel，遇到配额限制时自动切换到 Serveo SSH 隧道；地址同时写入 `backend/data/public-url.txt`。

停止公网服务：

```powershell
.\stop.ps1
```

守护进程会在后端或隧道异常退出时自动拉起。临时隧道适合演示和 24 小时访问；如果隧道重启，地址可能变化，电脑也需要保持开机联网。需要固定域名和 SLA 时，使用下文的 Docker / Render / VPS 部署，或改用登录后的 Cloudflare Named Tunnel。

## 演示账号

| 角色 | 账号 | 密码 | 登录后入口 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `admin123` | `/manager/home` |
| 研究员 | `researcher` | `research123` | `/front/home` |

首页游客可直接试问，不会保存对话。演示环境请勿上传真实敏感资料。

## 已实现功能

- **前端页面**：官网首页、登录/注册、问答研究台、知识图谱、资料与入库、专题研究、管理总览。
- **资料入库**：支持 PDF、DOCX、Markdown、TXT、CSV、JSON；自动执行“解析 → 描述 → 切分 → 向量化 → 抽取”，每阶段保存任务记录。
- **知识图谱**：实体、关系和来源句子一起保存；NetworkX 构建图谱，支持邻居、搜索、最短关系路径和社区统计。
- **混合检索**：中文双字/三字词切分 + 192 维哈希向量 + 关键词重合 + 实体增强 + 图谱扩展。
- **流式问答**：SSE 逐字返回，关键结论带 `[E1]` 引用；右侧展示原文、页码、匹配分数和图谱关系。
- **以图搜图**：上传现场图片并填写图片线索，检索相关手册段落。公网演示版使用文件名与文字线索进行语义检索，不调用外部视觉模型。
- **专题研究 Agent**：后台线程持续执行，冻结资料范围与 Skill，自动规划、取证、图谱补查、校验引用，输出 Markdown 报告与 `evidence.json`。
- **管理观测**：文档处理阶段、Agent 运行、工具调用分布、用户与研究记录。
- **DeepSeek 接入**：通过环境变量 `DEEPSEEK_API_KEY` 调用；未配置或调用失败时自动降级为本地抽取式答案/报告。
- **角色权限**：`ADMIN` / `USER`；页面路由守卫 + 后端接口鉴权双保险。

## 技术架构

```text
Vue 3 + Vite + DOMPurify + Markdown
                │
                ▼
FastAPI ── JWT 鉴权 ── SSE 流式回答 ── 静态 SPA 托管
   │
   ├── SQLite（16 张业务表，WAL 模式）
   ├── NetworkX（进程内图查询、最短路、社区）
   ├── 本地混合检索（关键词 + 哈希向量 + 图谱增强）
   ├── DeepSeek（可选：问答 / 专题报告）
   └── 后台研究线程（计划、事件、证据、产物）
```

### 核心目录

```text
backend/
  app/
    main.py                 FastAPI 接口与 SPA 托管
    database.py             SQLite 表结构与连接
    auth.py                 PBKDF2 密码 + JWT
    seed.py                 5 本设备手册与演示数据
    services/
      documents.py          解析、切分、实体关系抽取
      rag.py                混合检索与证据格式化
      graph_service.py      NetworkX 图谱与最短路
      llm.py                DeepSeek 调用与本地兜底
      research.py           后台研究 Agent
frontend/
  src/
    views/                  首页、登录、问答、图谱、入库、研究、管理
    components/             站点导航、工作台壳、交互证据图谱
    styles.css              设计令牌与公共样式
scripts/                    公网守护、启动、停止脚本
sql/schema.sql              SQLite 建表脚本
```

## 数据模型

SQLite 数据库位于 `backend/data/graphrag.db`，首次启动自动初始化并写入演示数据。建表语句见 `sql/schema.sql`。

| 业务域 | 表 |
| --- | --- |
| 账号 | `users` |
| 知识资源 | `knowledge_bases`、`documents`、`document_tasks`、`doc_elements`、`knowledge_chunks` |
| 图谱 | `entities`、`relations`、`entity_mentions` |
| 问答 | `qa_sessions`、`qa_messages`、`message_references` |
| 专题研究 | `research_tasks`、`research_events`、`research_evidence`、`research_artifacts`、`research_skills` |
| 运行观测 | `agent_runs`、`tool_call_logs`、`model_configs` |

说明：为了做到真正的一键启动和 24 小时公网演示，本项目用 SQLite 承载业务数据、NetworkX 构建内存图、哈希向量做本地混合检索，不依赖外部 MySQL、PostgreSQL/PGVector 服务。若迁移到生产集群，可按 `sql/schema.sql` 和 `services/` 边界替换存储层。

## 本地开发

### 后端

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 9090 --app-dir backend
```

### 前端

```powershell
cd frontend
npm install
npm run dev
```

开发地址 `http://localhost:5173`，Vite 会把 `/api` 代理到 `http://127.0.0.1:9090`。

### 测试

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py -q
```

测试覆盖：健康检查、登录鉴权、图谱去重、资料上传处理、SSE 问答、后台专题研究、管理汇总和普通用户越权拦截。

## Docker / 固定部署

```powershell
$env:DEEPSEEK_API_KEY = "sk-..."
docker compose up -d --build
docker compose logs -f cloudflared
```

- 应用入口：`http://localhost:9090`
- `cloudflared` 日志里会出现公网地址。
- 数据目录 `backend/data` 已挂载，容器重建后业务数据保留。
- 也可将仓库连接到 Render：项目根目录已提供 `Dockerfile` 与 `render.yaml`；在平台里配置 `DEEPSEEK_API_KEY` 环境变量即可。

## 环境变量

复制 `.env.example` 后按需填写：

| 变量 | 说明 |
| --- | --- |
| `PORT` | 后端端口，默认 `9090` |
| `DEEPSEEK_API_KEY` | DeepSeek API Key；不填则自动使用本地证据兜底 |
| `GRAPHRAG_LLM_MODEL` | 默认 `deepseek-chat` |
| `GRAPHRAG_LLM_BASE_URL` | 默认 `https://api.deepseek.com` |
| `GRAPHRAG_SECRET_KEY` | JWT 密钥；不填会自动生成并保存到 `backend/data/.jwt_secret` |

## 主要 API

- `POST /api/auth/login`、`POST /api/auth/register`、`GET /api/auth/me`
- `GET /api/overview`
- `GET /api/knowledge-bases`、`POST /api/knowledge-bases`
- `GET /api/documents`、`POST /api/documents/upload`、`POST /api/documents/{id}/process`、`GET /api/documents/{id}`
- `GET /api/graph`、`GET /api/graph/query`、`GET /api/graph/path`
- `POST /api/qa/ask`（SSE）、`GET /api/qa/sessions`、`GET /api/qa/sessions/{id}/messages`
- `POST /api/image-search`
- `POST /api/research/tasks`、`GET /api/research/tasks`、`GET /api/research/tasks/{id}`
- `GET /api/admin/summary`、`GET /api/admin/users`
- `GET /api/health`

## 当前演示边界

1. 图谱抽取使用设备领域词典 + 规则共现，结果可解释、可追溯；上传任意新领域资料时，实体召回不如专用大模型抽取全面。
2. 以图搜图当前不调用图像识别模型，而是使用文件名和人工补充的“图片线索”做检索；接口与页面结构已留好，可替换为视觉模型。
3. 专题研究是后台线程 + SQLite 持久化，不是跨机器的分布式任务队列；单机演示足够，生产应改用 Celery/RQ/Arq。
4. 临时公网隧道（Cloudflare Quick Tunnel / Serveo）在重启后地址可能变化，且演示电脑需要保持开机联网。固定 24 小时 SLA 应使用云主机、Render 或带固定域名的 Cloudflare Named Tunnel。
