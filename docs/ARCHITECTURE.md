# 兔南 TUNAN 架构说明

## 1. 设计目标

兔南解决的问题不是“把数据从 A 搬到 B”，而是让整个数据流转过程**可理解、可审阅、可追踪、可复用**。因此系统被拆成五个清晰边界：

1. **接入层**：连接器登记与文件接入；
2. **规划层**：ETL-Agent 把自然语言需求变成结构化方案；
3. **执行层**：确定性 ETL 引擎执行转换、质量门、物化；
4. **资产层**：数据目录、样例、字段结构与血缘；
5. **观测层**：运行日志、质量分、空间动态与审计。

## 2. 运行时结构

```text
Browser (Vue 3 SPA)
  |-- GET/POST /api/*  (JWT Bearer)
  v
FastAPI (backend/app/main.py)
  |-- auth.py          PBKDF2 / JWT / current_user / admin_guard
  |-- seed.py          幂等演示数据
  |-- services/agent.py
  |     |-- local_plan()       规则规划器（永远可用）
  |     `-- _llm_plan()        OpenAI 兼容模型（可选）+ 字段安全校验
  `-- services/engine.py
        |-- _apply_transform() select/filter/dedupe/cast/derive/aggregate/sort/limit/mask
        |-- _apply_quality()   not_null/unique/min/max/regex
        |-- execute_pipeline() 运行记录 + 日志 + 物化 dataset_rows + 血缘
        `-- run_due_pipelines() 轻量调度器
  |
  v
SQLite WAL (backend/data/tunan.db)
```

## 3. 两种前端运行模式

### 3.1 FastAPI 模式

- `npm run build` 时 `VITE_STATIC_MODE` 未设置，前端走 `api.js` 请求真实后端；
- FastAPI 托管 `frontend/dist`，Hash/History 路由都能正常刷新；
- 登录后获取 JWT，后续请求携带 `Authorization: Bearer <token>`；
- 上传、保存、运行、目录数据全部持久化到 SQLite。

### 3.2 GitHub Pages 静态模式

- `npm run build:github` 读取 `frontend/.env.github`；
- `VITE_STATIC_MODE=true`，路由切换为 Hash 模式，`base=/tunan-etl/`；
- `store.js` 走 `demo.js` 的本地分支，数据快照保存在 `localStorage`；
- 所有核心交互——Agent 规划、保存流水线、运行模拟、上传 CSV/JSON、测试连接器、查看日志与血缘——均在浏览器内完成；
- 两种模式共用同一套组件、页面与状态结构，不维护两份 UI。

## 4. 数据执行模型

### 4.1 节点类型

| 类型 | 作用 | 关键配置 |
| --- | --- | --- |
| `source` | 读取连接器数据 | `object` / `topic` |
| `agent_map` | 字段语义对齐 | `mapping` |
| `filter` | 条件过滤 | `field`, `op`, `value` / `filters` |
| `dedupe` | 主键幂等去重 | `keys` |
| `cast` | 类型修正 | `field`, `to` 或 `fields[]` |
| `derive` | 分桶、拼接、表达式 | `field`, `operation`, `source`, `expr` |
| `aggregate` | 分组汇总 | `group_by`, `metric`, `op`, `as` 或 `metrics[]` |
| `sort` / `limit` | 排序与截断 | `field`/`fields[]`, `count` |
| `mask` | 脱敏 | `field`, `keep` |
| `quality` | 质量门 | `pipeline.quality_rules` |
| `sink` | 写入目标表 | `target` |

### 4.2 执行流程

1. `POST /api/pipelines/{id}/run` 创建 `pipeline_runs` 记录，状态 `running`；
2. 按 `steps_json` 顺序执行每个节点，记录耗时与日志；
3. 转换节点过滤 / 去重 / 限制掉的行会累计到 `rows_rejected`；
4. 质量门执行规则，强拦截的行不进入后续步骤；
5. 输出表名由 `pipeline.target_name` 生成；
6. `datasets` 与 `dataset_rows` 更新为本轮输出，写入样例、列类型、质量分与血缘；
7. 更新流水线最近运行时间、成功率与平均耗时；
8. 写入 `audit_logs`。

### 4.3 Agent 方案安全校验

模型生成方案后，`agent.py` 会：

- 要求至少 3 个步骤，并限制为引擎支持的类型；
- 根据数据源真实样例行推断 `source_columns`；
- 逐节点检查引用的字段是否存在；映射、衍生、聚合产生的新字段会加入已知集合；
- 任何引用未知字段、结构不合法的方案都会被丢弃并回退本地规则 Agent；
- 生成的方案始终保存为 `draft`，不会直接上线或运行。

## 5. 数据库

详见 `sql/schema.sql`。核心约定：

- SQLite 使用 WAL、外键、`busy_timeout=30s`；
- API 每次请求新建短连接，由 `get_conn()` 统一提交 / 回滚；
- JSON 字段统一使用 `*_json` 列，由服务层序列化；
- 审计表不依赖业务表，删除资源后仍保留操作记录。

## 6. 前端设计系统

- **色彩**：电光蓝 `#2038F5` 主信号、信号橙 `#FF5B2E` 运行与 Agent、墨黑 `#0D1321` 控制台、雾白 `#F4F6FB` 信息底；
- **字体**：Noto Sans SC Variable（中文）+ Space Grotesk Variable（英文/数字）；
- **识别物**：首页与工作区共用“数据流轨”画布，节点按真实执行顺序排布，运行时逐节点点亮；
- **响应式**：1440 / 1024 / 768 / 375 四档均做布局收敛，移动端侧边栏变成抽屉，画布横向滚动；
- **可访问性**：键盘焦点环、语义按钮、`aria-label`、`aria-live` 日志、`aria-selected` 标签、减少动效媒体查询。

## 7. 部署拓扑

- **Pages**：`gh-pages` 分支 → 静态 SPA；
- **单机一键公网**：`start-online.bat` → `online.ps1` → FastAPI + Cloudflare/Serveo 守护进程；
- **Docker Compose**：`app` + `cloudflared`，SQLite 目录挂载；
- **Render**：`render.yaml` 的 Docker Web Service；
- **生产建议**：在反向代理后运行 FastAPI，TLS 终止在代理，环境变量注入密钥，数据库迁移到 PostgreSQL，执行器迁移到独立 Worker。
