# 兔南 TUNAN · ETL-Agent 数据集成平台

把连接器、转换、质量门、运行观测和 ETL-Agent 收进同一张画布：说清目标，Agent 起草流水线；工程师审阅后保存、上线和运行；每次执行都留下行数、日志、质量分和血缘证据。

- **GitHub 仓库**：https://github.com/wine1133/tunan-etl
- **GitHub Pages 在线演示**：https://wine1133.github.io/tunan-etl/
- **技术栈**：Vue 3 + Vite · FastAPI · SQLite（WAL）· JWT · Docker · GitHub Actions

> GitHub Pages 版是“零后端”的完整交互演示，数据保存在浏览器 `localStorage`；本地 / Docker 版连接真实 FastAPI 与 SQLite，上传文件、保存流水线、运行转换和输出数据集都会落到数据库。

## 一分钟看懂

1. **接入**：数据库、REST API、飞书、企业微信、Kafka、对象存储、支付账单或本地 CSV / JSON。
2. **编排**：在工作室里可视化增删节点、调整顺序、配置映射、过滤、去重、聚合和质量规则；也可以让 ETL-Agent 用一句话生成草稿。
3. **运行**：手动触发或按计划执行，逐节点写入运行日志，输出真实的数据集样例。
4. **观测**：在运行观测中定位失败节点，在数据目录中查看字段覆盖率与完整血缘。
5. **上线**：Pages 静态演示、本地一键公网隧道、Docker 和 GitHub Actions 四条路径都已准备好。

## 页面与功能

| 页面 | 路径 | 能力 |
| --- | --- | --- |
| 品牌首页 | `/` | 产品叙事、可交互数据流编排示意、场景化 Agent 方案预览 |
| 登录 / 注册 | `/login` | JWT 登录、注册、演示账号一键填充 |
| 总览指挥台 | `/app` | 健康度、24h 吞吐、在线流水线、Agent 发现、连接器健康、空间动态 |
| 流水线库 | `/app/pipelines` | 搜索、状态 / 业务域筛选、节点拓扑预览、一键运行 |
| 编排工作室 | `/app/studio/:id?` | 画布 / 列表视图、节点配置、质量规则、调度、运行日志、数据预览、质量报告 |
| 连接器 | `/app/connectors` | 连接器目录、搜索筛选、测试连接、新建连接、上传 CSV / JSON |
| 运行观测 | `/app/runs` | 运行筛选、耗时条、行数与质量分、运行抽屉、日志时间线、再次运行 |
| 数据目录 | `/app/catalog` | 数据资产列表、样例预览、字段结构、覆盖率、血缘链路 |
| ETL-Agent | `/app/agent` | 需求对话、思考过程、流水线方案卡、解释与质量守门、保存并运行 |

### 已落地的后端能力

- **认证与权限**：PBKDF2-SHA256（260,000 轮）密码哈希、JWT 7 天有效期、`ADMIN / USER / VIEWER` 角色、管理员审计接口。
- **连接器**：连接器登记、连接测试、CSV / JSON / NDJSON 上传（5MB、5000 行上限）、GB18030 兼容、样例行入库。
- **真实 ETL 执行引擎**：`source`、`agent_map`、`filter`、`dedupe`、`cast`、`derive`、`aggregate`、`sort`、`limit`、`mask`、`quality`、`sink`。
- **数据质量**：`not_null`、`unique`、`min`、`max`、`regex`；强拦截与告警分级，运行记录保存得分与拦截行数。
- **ETL-Agent**：优先调用 DeepSeek（OpenAI 兼容接口）；未配置或生成结果不安全时自动回退到内置规则 Agent，并对字段做安全校验，拒绝编造字段。
- **数据目录**：物化输出行、样例 JSON、字段类型与覆盖率、质量分、来源连接器、流水线与处理步骤血缘。
- **可观测与审计**：运行日志、运行状态、行数、字节量、质量分、空间动态与 `audit_logs`。
- **轻量调度器**：服务进程内后台线程读取 `online` 且启用调度的流水线，支持 `*/N * * * *` 与 `M H * * *`。
- **安全默认值**：Pydantic 输入校验、CORS 可配置、安全响应头、上传上限、路径穿越防护、Vue 默认转义、无 `v-html`。

## 技术架构

```mermaid
flowchart LR
    B[Vue 3 + Vite<br/>9 个页面] -->|REST / JWT| A[FastAPI]
    B -.->|Pages 静态模式<br/>localStorage| P[GitHub Pages]
    A --> E[ETL 执行引擎]
    A --> G[ETL-Agent 规划器]
    A --> S[轻量调度线程]
    E --> D[(SQLite WAL)]
    G --> D
    S --> E
    G -.可选.-> L[DeepSeek / OpenAI 兼容模型]
    E --> C[连接器样例数据]
    E --> Q[质量门]
    E --> O[数据集与血缘]
```

### 目录结构

```text
backend/
  app/
    main.py                 FastAPI 接口、安全头、静态 SPA 托管
    database.py             SQLite Schema、WAL 连接
    auth.py                 PBKDF2 + JWT + 当前用户
    seed.py                 用户、连接器、流水线、运行、数据集演示数据
    services/
      engine.py             转换执行、质量门、运行日志、物化、调度判断
      agent.py              本地规则 Agent、DeepSeek 调用、方案安全校验
  tests/test_api.py         API 与 ETL 端到端测试
frontend/
  src/
    views/                  首页、登录、总览、流水线、工作室、连接器、运行、目录、Agent
    components/             品牌、壳层、状态、连接器图标、吞吐图、Toast
    lib/                    API 封装、静态演示数据、统一 store、格式化
  .env.github               GitHub Pages 构建变量
scripts/
  online.py                 后端 + 公网隧道守护进程
  launch_online.py          后台启动并等待公网地址
  stop_online.py            停止本地服务与隧道
  publish_github_pages.py   把 dist 发布到 gh-pages 并开启 Pages
  export_schema.py          从运行时 Schema 生成 sql/schema.sql
sql/schema.sql              DBA 可审阅建表脚本
Dockerfile / docker-compose.yml / render.yaml
```

## 本地启动

### 最简单：Windows 双击 / 一条命令

```powershell
.\start-local.ps1
```

浏览器打开 `http://127.0.0.1:9090`。

### 演示账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 管理员 | `admin` | `tunan2026` |
| 数据架构师 | `analyst` | `tunan2026` |
| 值班工程师 | `operator` | `tunan2026` |

### 手动开发

```powershell
# 后端
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-dev.txt
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 9090 --app-dir backend

# 前端（另一个终端）
cd frontend
npm ci
npm run dev
```

开发地址：`http://localhost:5173`，Vite 自动把 `/api` 代理到 `http://127.0.0.1:9090`。

## 一键上网

Windows 双击 `start-online.bat`，或在 PowerShell 运行：

```powershell
.\online.ps1
```

脚本会自动：检查 Python 依赖哈希 → 安装前端依赖（如缺失）→ 构建生产包 → 启动 FastAPI → 启动公网隧道守护进程 → 输出公网地址。默认尝试 Cloudflare Quick Tunnel，不可用时自动切换 Serveo SSH 隧道。守护进程会监控后端与隧道并在异常时拉起。

停止：

```powershell
.\stop.ps1
```

说明：免费临时隧道的地址可能在重启后变化，并且需要本机保持开机联网。固定域名与 SLA 请使用下面的 Docker / Render / 云主机，或 Cloudflare Named Tunnel。

## 上线 GitHub 与 GitHub Pages

仓库已配置 Pages 发布脚本：

```powershell
cd frontend
npm run build:github
cd ..
python scripts\publish_github_pages.py gh-pages
```

脚本会通过 GitHub API 把 `frontend/dist` 发布到 `gh-pages` 分支，并将仓库 Pages 来源设置为该分支，最终地址：

```text
https://wine1133.github.io/tunan-etl/
```

推送到 `main` 时，GitHub Actions 会自动运行后端测试与前端两种构建（见 `.github/workflows/ci.yml`）。

## Docker 与固定部署

```powershell
Copy-Item .env.example .env
# 如需真实大模型，编辑 .env 填写 DEEPSEEK_API_KEY
docker compose up -d --build
docker compose logs -f cloudflared
```

- 应用入口：`http://localhost:9090`
- `backend/data` 已挂载为持久卷，保留 SQLite 数据库与上传样例。
- `render.yaml` 可直接用于 Render Blueprint，Docker 镜像也适用于任意容器平台。

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PORT` | `9090` | 服务端口 |
| `DEEPSEEK_API_KEY` | 空 | DeepSeek / OpenAI 兼容模型 Key；为空时使用本地规则 Agent |
| `TUNAN_LLM_MODEL` | `deepseek-chat` | 模型名 |
| `TUNAN_LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容接口地址 |
| `TUNAN_SECRET_KEY` | 自动生成 | JWT 签名密钥；生产环境务必显式设置 |
| `TUNAN_CORS_ORIGINS` | `*` | 逗号分隔的前端来源 |
| `TUNAN_DATA_DIR` | `backend/data` | SQLite 与密钥文件目录 |
| `TUNAN_DB_PATH` | `backend/data/tunan.db` | 数据库文件路径 |
| `TUNAN_FRONTEND_DIST` | `frontend/dist` | 静态 SPA 构建目录 |
| `TUNAN_SCHEDULER_ENABLED` | `1` | 是否启用后台调度线程 |

## 数据模型

SQLite 数据库位于 `backend/data/tunan.db`，首次启动自动初始化并写入演示数据。当前 Schema 由 `backend/app/database.py` 管理，运行 `python scripts/export_schema.py` 可同步生成 `sql/schema.sql`。

| 表 | 作用 |
| --- | --- |
| `users` | 账号、PBKDF2 密码哈希、角色、状态 |
| `connectors` | 数据源登记、类型、分类、健康分、配置与上传样例行 |
| `pipelines` | 流水线元数据、调度、节点、质量规则、成功率 |
| `pipeline_runs` | 每次运行的输入 / 输出 / 拦截 / 耗时 / 日志 / 质量分 |
| `datasets` | 数据资产、字段、样例、质量、血缘 |
| `dataset_rows` | 运行后物化的输出行 |
| `agent_sessions` / `agent_messages` | ETL-Agent 对话与方案 JSON |
| `audit_logs` | 关键操作审计记录 |

## API 速览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `POST` | `/api/auth/login`、`/api/auth/register` | 登录 / 注册 |
| `GET` | `/api/auth/me`、`/api/bootstrap` | 当前用户 / 工作台首屏数据 |
| `GET` | `/api/overview` | 总览统计、吞吐、洞察、动态 |
| `GET/POST` | `/api/connectors` | 连接器列表 / 新建 |
| `POST` | `/api/connectors/{id}/test` | 连接测试 |
| `POST` | `/api/connectors/upload` | 上传 CSV / JSON / NDJSON |
| `GET/POST` | `/api/pipelines` | 流水线列表 / 新建 |
| `GET/PUT/DELETE` | `/api/pipelines/{id}` | 流水线详情 / 更新 / 删除 |
| `POST` | `/api/pipelines/{id}/run` | 执行流水线并物化输出 |
| `GET` | `/api/runs`、`/api/runs/{id}` | 运行列表 / 运行详情 |
| `GET` | `/api/datasets`、`/api/datasets/{id}`、`/api/datasets/{id}/rows` | 数据目录 / 详情 / 物化行 |
| `POST` | `/api/agent/plan`、`/api/agent/apply` | Agent 生成方案 / 应用为草稿流水线 |
| `GET` | `/api/admin/audit` | 管理员审计（需 `ADMIN`） |

详细说明见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) 与 [docs/API.md](docs/API.md)。

## 测试与质量门

```powershell
# 后端：6 组测试，覆盖鉴权、首屏数据、Agent、CSV 上传、质量门、数据目录、越权拦截
.\.venv\Scripts\python.exe -m pytest

# 前端：本地模式构建 & GitHub Pages 构建
cd frontend
npm run build
npm run build:github
```

GitHub Actions 在每次 push / PR 时运行同样的后端测试和前端双构建。

## 生产级说明与边界

这是一个**可单机生产部署的完整基线**，不是把演示按钮包一层壳：

- 真实 SQL 事务、WAL、外键、唯一约束与索引；
- 真实文件解析、转换执行、质量拦截、物化输出与血缘；
- 真实密码哈希、JWT、角色边界、审计与安全响应头；
- 可重复的 Docker 构建、健康检查、CI 测试与 Pages 发布脚本；
- 可选 DeepSeek 模型调用，所有模型方案先经过字段安全校验，不安全自动回退本地规划器。

如果业务量扩大到多租户、海量数据或高可用要求，建议按现有边界升级：

1. 将 `database.py` 的 SQLite 连接替换为 PostgreSQL，并用连接池；
2. 将 `pipeline_runs` 的执行从同步请求移到 Arq / Celery / Temporal 工作流；
3. 将调度线程替换为独立调度服务，并增加失败重试、告警通知与并发租约；
4. 将大文件接入改为分片上传与对象存储，敏感连接器密钥接入 KMS / Vault；
5. 在网关层增加登录限流、IP 白名单、TLS 与集中日志。

## 安全提示

- 演示账号仅用于本地与 Pages 演示；部署到公网前请修改密码或关闭自助注册。
- 不要把数据库密码、API Key 写进连接器配置或提交到仓库；使用环境变量或密钥管理服务。
- Pages 静态版的所有数据仅在当前浏览器本地保存，不会上传到任何服务器。
- 免费公网隧道地址会变化，且流量经过第三方隧道服务；敏感数据请使用自有域名和服务器。

## License

MIT
