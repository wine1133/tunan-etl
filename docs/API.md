# 兔南 TUNAN API 文档

所有接口返回统一结构：

```json
{ "code": 0, "msg": "success", "data": {} }
```

除 `/api/health`、`/api/auth/login`、`/api/auth/register` 外，接口都需要：

```http
Authorization: Bearer <JWT>
```

## 1. 健康检查

### `GET /api/health`

返回服务状态、时间和版本。

## 2. 认证

### `POST /api/auth/login`

```json
{ "username": "admin", "password": "tunan2026" }
```

返回用户信息与 `token`。

### `POST /api/auth/register`

```json
{ "username": "new_user", "password": "至少8位密码", "nickname": "显示名称" }
```

用户名仅允许字母、数字、下划线、短横线。

### `GET /api/auth/me`

返回当前登录用户。

## 3. 工作台首屏

### `GET /api/bootstrap`

一次返回：`user`、`overview`、`connectors`、`pipelines`、`runs`、`datasets`、`agent_history`。前端首次进入工作台只发这一个请求。

### `GET /api/overview`

返回 `stats`、`throughput`、`recent_runs`、`top_pipelines`、`connector_health`、`datasets`、`insights`、`activity`。

## 4. 连接器

### `GET /api/connectors`

返回所有连接器，敏感配置不会下发。

### `POST /api/connectors`

```json
{
  "name": "生产订单 PostgreSQL",
  "type": "PostgreSQL",
  "category": "数据库",
  "description": "订单与履约主库",
  "status": "connected",
  "icon_key": "database",
  "color": "#2F6FED",
  "config": {}
}
```

### `POST /api/connectors/{id}/test`

把连接器标记为可用并更新健康分。

### `POST /api/connectors/upload`

`multipart/form-data`：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `file` | File | `.csv` / `.json` / `.ndjson`，最大 5MB、最多 5000 行 |
| `name` | string | 连接器名称，可选 |
| `category` | string | 默认 `文件` |

上传成功后连接器 `config.rows` 保存前 500 行样例，可直接用于流水线运行。

## 5. 流水线

### `GET /api/pipelines?status=online&q=订单`

返回流水线列表；`steps`、`quality_rules`、`tags` 已解析为 JSON 数组。

### `POST /api/pipelines`

```json
{
  "name": "每日经营日报",
  "description": "按渠道汇总有效订单 GMV",
  "folder": "经营分析",
  "status": "draft",
  "schedule": "0 8 * * *",
  "schedule_enabled": false,
  "mode": "batch",
  "tags": ["经营", "日报"],
  "source_connector_id": 1,
  "target_name": "ads_daily_business",
  "steps": [
    { "id": "source", "type": "source", "name": "读取订单", "subtitle": "orders", "config": {} },
    { "id": "quality", "type": "quality", "name": "质量门", "subtitle": "GMV 非负", "config": {} },
    { "id": "sink", "type": "sink", "name": "写入指标表", "subtitle": "ads_daily_business", "config": { "target": "ads_daily_business" } }
  ],
  "quality_rules": [
    { "field": "gmv", "rule": "min", "value": 0, "level": "error" }
  ]
}
```

### `GET /api/pipelines/{id}`

返回 `{ pipeline, runs }`。

### `PUT /api/pipelines/{id}`

请求体与创建一致，更新并写入审计。

### `DELETE /api/pipelines/{id}`

删除流水线及其运行记录。

### `POST /api/pipelines/{id}/run`

```json
{ "trigger": "manual" }
```

同步执行并返回运行记录，含 `status`、`rows_read`、`rows_written`、`rows_rejected`、`duration_ms`、`quality_score`、`logs`。

## 6. 运行观测

### `GET /api/runs?limit=60&status=failed&pipeline_id=2`

### `GET /api/runs/{id}`

返回单次运行与解析后的日志数组。

## 7. 数据目录

### `GET /api/datasets`

返回所有数据资产（包含 `columns`、`sample`、`lineage`）。

### `GET /api/datasets/{id}`

返回资产详情与 `materialized_rows`。

### `GET /api/datasets/{id}/rows?limit=50`

返回物化输出行。

## 8. ETL-Agent

### `POST /api/agent/plan`

```json
{ "prompt": "把订单数据按渠道汇总成每日经营日报，并检查 GMV 不为负数" }
```

返回：

```json
{
  "name": "每日经营日报",
  "description": "...",
  "source_connector_id": 1,
  "target_name": "ads_daily_business",
  "schedule": "0 8 * * *",
  "steps": [],
  "quality_rules": [],
  "explanation": [],
  "confidence": 0.95,
  "generated_by": "tunan-local-agent",
  "session_id": 12
}
```

### `POST /api/agent/apply`

```json
{ "plan": { "...": "plan object" }, "session_id": 12 }
```

保存为 `draft` 流水线，不自动上线或运行。

### `GET /api/agent/history`

返回当前用户的 Agent 会话与最近消息。

## 9. 管理员

### `GET /api/admin/audit`

仅 `ADMIN` 可访问，返回最近 100 条审计记录。

## 10. 错误码

| HTTP | 含义 |
| --- | --- |
| `400` | 请求内容不合法 / 文件解析失败 / 节点类型不支持 |
| `401` | 未登录、Token 过期或无效 |
| `403` | 权限不足（例如普通用户访问管理员接口） |
| `404` | 资源不存在 |
| `409` | 注册时账号已存在 |
| `413` | 上传文件超过 5MB |
| `422` | Pydantic 字段校验失败 |
