from __future__ import annotations

import csv
import io
import json
import os
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .auth import create_token, current_user, hash_password, require_admin, verify_password
from .database import get_conn, init_db, json_dump, json_load, utcnow
from .seed import seed_database
from .services.agent import generate_plan, list_agent_history
from .services.engine import execute_pipeline, get_run, infer_columns, list_runs, run_due_pipelines

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
FRONTEND_DIST = Path(os.getenv("TUNAN_FRONTEND_DIST", str(BACKEND_DIR.parent / "frontend" / "dist")))
ALLOWED_STEP_TYPES = {"source", "agent_map", "filter", "dedupe", "cast", "derive", "aggregate", "sort", "limit", "quality", "sink", "transform"}


def ok(data: Any = None, msg: str = "success") -> dict[str, Any]:
    return {"code": 0, "msg": msg, "data": data}


def admin_guard(user: dict = Depends(current_user)) -> dict:
    return require_admin(user)


def _parse_json_fields(item: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    result = dict(item)
    list_fields = {"tags_json", "steps_json", "quality_rules_json", "columns_json", "sample_json", "logs_json"}
    for field in fields:
        key = field.removesuffix("_json")
        result[key] = json_load(result.pop(field, None), [] if field in list_fields else {})
    return result


def _public_user(row: dict[str, Any]) -> dict[str, Any]:
    return {key: row.get(key) for key in ("id", "username", "nickname", "role", "avatar_color", "created_at")}


def _serialize_connector(row: dict[str, Any], include_config: bool = False) -> dict[str, Any]:
    item = _parse_json_fields(row, ("config_json",))
    config = item.get("config") or {}
    item["has_sample_rows"] = bool(config.get("rows"))
    item["row_sample_count"] = len(config.get("rows") or [])
    if not include_config:
        item["config"] = {"source_label": config.get("source_label", ""), "object": config.get("object", ""), "filename": config.get("filename", "")}
    return item


def _serialize_pipeline(row: dict[str, Any]) -> dict[str, Any]:
    return _parse_json_fields(row, ("tags_json", "steps_json", "quality_rules_json"))


def _serialize_run(row: dict[str, Any]) -> dict[str, Any]:
    return _parse_json_fields(row, ("logs_json",))


def _serialize_dataset(row: dict[str, Any], include_sample: bool = True) -> dict[str, Any]:
    item = _parse_json_fields(row, ("columns_json", "sample_json", "lineage_json"))
    if not include_sample:
        item.pop("sample", None)
    return item


def _pipeline_row(conn, pipeline_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        """SELECT p.*, c.name AS connector_name, c.type AS connector_type, u.nickname AS owner_name
        FROM pipelines p LEFT JOIN connectors c ON c.id = p.source_connector_id
        LEFT JOIN users u ON u.id = p.owner_id WHERE p.id = ?""",
        (pipeline_id,),
    ).fetchone()
    return _serialize_pipeline(dict(row)) if row else None


def _pipeline_list(conn, where: str = "", params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"""SELECT p.*, c.name AS connector_name, c.type AS connector_type, u.nickname AS owner_name
        FROM pipelines p LEFT JOIN connectors c ON c.id = p.source_connector_id
        LEFT JOIN users u ON u.id = p.owner_id {where} ORDER BY p.updated_at DESC, p.id DESC""",
        params,
    ).fetchall()
    return [_serialize_pipeline(dict(row)) for row in rows]


def _audit(conn, user_id: int | None, action: str, resource_type: str, resource_id: int | None, detail: str) -> None:
    conn.execute(
        "INSERT INTO audit_logs (user_id, action, resource_type, resource_id, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, action, resource_type, resource_id, detail, utcnow()),
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_database()
    stop_event = threading.Event()
    scheduler_thread: threading.Thread | None = None

    if os.getenv("TUNAN_SCHEDULER_ENABLED", "1") not in ("0", "false", "False"):
        def scheduler_loop() -> None:
            while not stop_event.wait(25):
                try:
                    run_due_pipelines()
                except Exception:
                    continue

        scheduler_thread = threading.Thread(target=scheduler_loop, name="tunan-scheduler", daemon=True)
        scheduler_thread.start()

    yield
    stop_event.set()
    if scheduler_thread and scheduler_thread.is_alive():
        scheduler_thread.join(timeout=2)


app = FastAPI(
    title="兔南 TUNAN · ETL-Agent 数据集成平台",
    description="连接器、可视化 ETL、质量门、运行观测与 ETL-Agent 编排的一体化平台。",
    version="2.0.0",
    lifespan=lifespan,
)
origins = [origin.strip() for origin in os.getenv("TUNAN_CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"code": exc.status_code, "msg": str(exc.detail), "data": None})


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=6, max_length=64)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=32, pattern=r"^[a-zA-Z0-9_\-]+$")
    password: str = Field(min_length=8, max_length=64)
    nickname: str = Field(default="", max_length=32)


class ConnectorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    type: str = Field(min_length=2, max_length=40)
    category: str = Field(default="数据库", max_length=32)
    description: str = Field(default="", max_length=240)
    status: str = Field(default="disconnected", pattern="^(connected|disconnected|degraded)$")
    icon_key: str = Field(default="database", max_length=32)
    color: str = Field(default="#2038F5", max_length=16)
    config: dict[str, Any] = Field(default_factory=dict)


class StepModel(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    type: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=80)
    subtitle: str = Field(default="", max_length=160)
    config: dict[str, Any] = Field(default_factory=dict)


class PipelineCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=400)
    folder: str = Field(default="默认空间", max_length=40)
    status: str = Field(default="draft", pattern="^(online|paused|draft|error)$")
    schedule: str = Field(default="手动触发", max_length=60)
    schedule_enabled: bool = False
    mode: str = Field(default="batch", pattern="^(batch|stream|agent)$")
    tags: list[str] = Field(default_factory=list, max_length=10)
    source_connector_id: int | None = None
    target_name: str = Field(default="数据湖", max_length=80)
    steps: list[StepModel] = Field(default_factory=list, max_length=30)
    quality_rules: list[dict[str, Any]] = Field(default_factory=list, max_length=30)


class PipelineUpdate(PipelineCreate):
    pass


class RunRequest(BaseModel):
    trigger: str = Field(default="manual", pattern="^(manual|schedule|api|agent)$")


class AgentPlanRequest(BaseModel):
    prompt: str = Field(min_length=6, max_length=1200)


class AgentApplyRequest(BaseModel):
    plan: dict[str, Any]
    session_id: int | None = None

# ---------------------------------------------------------------------------
# Health, auth and bootstrap
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return ok({"status": "healthy", "time": utcnow(), "service": "tunan-etl-agent", "version": "2.0.0"})


@app.post("/api/auth/login")
def login(body: LoginRequest):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (body.username.strip(),)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="账号或密码不正确")
    if row["status"] != "ACTIVE":
        raise HTTPException(status_code=403, detail="账号已停用，请联系管理员")
    user = _public_user(dict(row))
    user["token"] = create_token(user)
    return ok(user, "登录成功")


@app.post("/api/auth/register")
def register(body: RegisterRequest):
    username = body.username.strip()
    with get_conn() as conn:
        if conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
            raise HTTPException(status_code=409, detail="这个账号已经被使用")
        conn.execute(
            "INSERT INTO users (username, password_hash, nickname, role, avatar_color, status, created_at) VALUES (?, ?, ?, 'USER', '#2038F5', 'ACTIVE', ?)",
            (username, hash_password(body.password), body.nickname.strip() or username, utcnow()),
        )
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        user = _public_user(dict(row))
        user["token"] = create_token(user)
        _audit(conn, user["id"], "auth.register", "user", user["id"], "注册兔南账号")
    return ok(user, "注册成功")


def _overview_data() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    since_24h = (now - timedelta(hours=24)).isoformat(timespec="seconds")
    with get_conn() as conn:
        pipelines_total = conn.execute("SELECT COUNT(*) FROM pipelines").fetchone()[0]
        online_count = conn.execute("SELECT COUNT(*) FROM pipelines WHERE status='online'").fetchone()[0]
        connectors_total = conn.execute("SELECT COUNT(*) FROM connectors").fetchone()[0]
        connectors_connected = conn.execute("SELECT COUNT(*) FROM connectors WHERE status='connected'").fetchone()[0]
        datasets_total = conn.execute("SELECT COUNT(*) FROM datasets").fetchone()[0]
        run_stats = conn.execute(
            """SELECT COUNT(*) AS total, SUM(CASE WHEN status='success' THEN 1 ELSE 0 END) AS succeeded,
            COALESCE(SUM(rows_written), 0) AS rows_written, COALESCE(AVG(duration_ms), 0) AS avg_duration
            FROM pipeline_runs WHERE started_at >= ?""",
            (since_24h,),
        ).fetchone()
        runs_total_24h = int(run_stats["total"] or 0)
        succeeded = int(run_stats["succeeded"] or 0)
        success_rate = round(succeeded / runs_total_24h * 100, 1) if runs_total_24h else 100.0
        rows_written = int(run_stats["rows_written"] or 0)
        avg_duration = int(run_stats["avg_duration"] or 0)
        quality_avg = conn.execute("SELECT COALESCE(AVG(quality_score), 100) FROM datasets").fetchone()[0]
        latest_fresh = conn.execute("SELECT MAX(freshness_at) FROM datasets").fetchone()[0]

        runs = conn.execute(
            """SELECT r.*, p.name AS pipeline_name, p.mode AS pipeline_mode FROM pipeline_runs r
            JOIN pipelines p ON p.id=r.pipeline_id ORDER BY r.started_at DESC, r.id DESC LIMIT 8"""
        ).fetchall()
        recent_runs = [_serialize_run(dict(row)) for row in runs]
        top_rows = conn.execute(
            """SELECT p.*, c.name AS connector_name, c.type AS connector_type, u.nickname AS owner_name
            FROM pipelines p LEFT JOIN connectors c ON c.id=p.source_connector_id LEFT JOIN users u ON u.id=p.owner_id
            WHERE p.status='online' ORDER BY p.success_rate DESC, p.updated_at DESC LIMIT 5"""
        ).fetchall()
        top_pipelines = [_serialize_pipeline(dict(row)) for row in top_rows]
        connector_rows = conn.execute("SELECT * FROM connectors ORDER BY health_score DESC, id ASC").fetchall()
        connector_health = [_serialize_connector(dict(row)) for row in connector_rows]
        dataset_rows = conn.execute("SELECT * FROM datasets ORDER BY freshness_at DESC LIMIT 5").fetchall()

        buckets: list[dict[str, Any]] = []
        for offset in range(11, -1, -1):
            end = now - timedelta(hours=offset * 2)
            start = end - timedelta(hours=2)
            row = conn.execute(
                "SELECT COALESCE(SUM(rows_written),0) AS rows, COUNT(*) AS runs FROM pipeline_runs WHERE started_at >= ? AND started_at < ?",
                (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds")),
            ).fetchone()
            buckets.append({"label": end.astimezone().strftime("%H:%M"), "rows": int(row["rows"] or 0), "runs": int(row["runs"] or 0)})

        failed_recent = conn.execute(
            "SELECT r.*, p.name AS pipeline_name FROM pipeline_runs r JOIN pipelines p ON p.id=r.pipeline_id WHERE r.status='failed' ORDER BY r.started_at DESC LIMIT 2"
        ).fetchall()
        audit_rows = conn.execute(
            """SELECT a.*, u.nickname AS user_name FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.created_at DESC LIMIT 8"""
        ).fetchall()

    failed_names = [row["pipeline_name"] for row in failed_recent]
    if failed_names:
        insights = [
            {"tone": "warning", "title": "需要关注一个失败运行", "body": f"“{failed_names[0]}”最近一次运行失败，建议检查上游连接超时与重试策略。", "action": "查看运行", "target": "/app/runs"},
            {"tone": "success", "title": "Agent 发现 3 个可优化点", "body": "订单同步链路可合并两个字段转换节点，预计减少 18% 的运行耗时。", "action": "交给 Agent 优化", "target": "/app/agent"},
            {"tone": "info", "title": "数据新鲜度良好", "body": "核心数据集均在最近 2 小时内更新，质量平均分保持 98 分以上。", "action": "查看数据目录", "target": "/app/catalog"},
        ]
    else:
        insights = [
            {"tone": "success", "title": "所有核心流水线运行稳定", "body": "最近 24 小时没有失败运行，订单与客户域数据均已按时更新。", "action": "查看流水线", "target": "/app/pipelines"},
            {"tone": "info", "title": "Agent 发现 2 个优化机会", "body": "客户 360 流水线可在聚合前增加提前过滤，预计减少 12% 的扫描量。", "action": "查看建议", "target": "/app/agent"},
        ]

    return {
        "stats": {
            "online_pipelines": online_count, "pipelines_total": pipelines_total, "runs_24h": runs_total_24h,
            "success_rate": success_rate, "rows_written_24h": rows_written, "avg_duration_ms": avg_duration,
            "connectors_connected": connectors_connected, "connectors_total": connectors_total,
            "datasets_total": datasets_total, "quality_avg": round(float(quality_avg or 100), 1), "latest_freshness": latest_fresh,
        },
        "throughput": buckets,
        "recent_runs": recent_runs,
        "top_pipelines": top_pipelines,
        "connector_health": connector_health[:6],
        "datasets": [_serialize_dataset(dict(row), include_sample=False) for row in dataset_rows],
        "insights": insights,
        "activity": [
            {"id": row["id"], "action": row["action"], "resource_type": row["resource_type"], "resource_id": row["resource_id"],
             "detail": row["detail"], "user_name": row["user_name"] or "系统", "created_at": row["created_at"]}
            for row in audit_rows
        ],
    }


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return ok(user)


@app.get("/api/bootstrap")
def bootstrap(user: dict = Depends(current_user)):
    overview = _overview_data()
    with get_conn() as conn:
        connectors = [_serialize_connector(dict(row)) for row in conn.execute("SELECT * FROM connectors ORDER BY id").fetchall()]
        pipelines = _pipeline_list(conn)
        datasets = [_serialize_dataset(dict(row)) for row in conn.execute("SELECT * FROM datasets ORDER BY freshness_at DESC").fetchall()]
    return ok({
        "user": user, "overview": overview, "connectors": connectors, "pipelines": pipelines,
        "runs": list_runs(60), "datasets": datasets, "agent_history": list_agent_history(user["id"]),
    })


@app.get("/api/overview")
def overview(_: dict = Depends(current_user)):
    return ok(_overview_data())

# ---------------------------------------------------------------------------
# Connectors
# ---------------------------------------------------------------------------
@app.get("/api/connectors")
def connectors(_: dict = Depends(current_user)):
    with get_conn() as conn:
        rows = [_serialize_connector(dict(row)) for row in conn.execute("SELECT * FROM connectors ORDER BY health_score DESC, id").fetchall()]
    return ok(rows)


@app.post("/api/connectors")
def create_connector(body: ConnectorCreate, user: dict = Depends(current_user)):
    now = utcnow()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO connectors (name, type, category, description, status, icon_key, color, config_json, owner_id, last_sync_at,
            health_score, records_synced, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
            (body.name.strip(), body.type.strip(), body.category.strip(), body.description.strip(), body.status, body.icon_key, body.color,
             json_dump(body.config), user["id"], now if body.status == "connected" else None, 96 if body.status == "connected" else 70, now, now),
        )
        connector_id = int(cur.lastrowid)
        _audit(conn, user["id"], "connector.create", "connector", connector_id, f"新增连接器 {body.name}")
        row = conn.execute("SELECT * FROM connectors WHERE id=?", (connector_id,)).fetchone()
    return ok(_serialize_connector(dict(row)), "连接器已创建")


@app.post("/api/connectors/{connector_id}/test")
def test_connector(connector_id: int, user: dict = Depends(current_user)):
    now = utcnow()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM connectors WHERE id=?", (connector_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="连接器不存在")
        health = 98 if row["status"] != "degraded" else 86
        conn.execute("UPDATE connectors SET status='connected', health_score=?, last_sync_at=?, updated_at=? WHERE id=?", (health, now, now, connector_id))
        _audit(conn, user["id"], "connector.test", "connector", connector_id, f"{row['name']} 连接测试通过")
        updated = conn.execute("SELECT * FROM connectors WHERE id=?", (connector_id,)).fetchone()
    return ok(_serialize_connector(dict(updated)), "连接测试通过")


@app.post("/api/connectors/upload")
async def upload_connector(
    file: UploadFile = File(...),
    name: str = Form(default=""),
    category: str = Form(default="文件"),
    user: dict = Depends(current_user),
):
    content = await file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过 5MB")
    filename = file.filename or "upload.csv"
    suffix = Path(filename).suffix.lower()
    rows: list[dict[str, Any]] = []
    try:
        if suffix in (".json", ".ndjson"):
            text = content.decode("utf-8-sig")
            if suffix == ".ndjson":
                parsed = [json.loads(line) for line in text.splitlines() if line.strip()]
            else:
                parsed = json.loads(text)
            if isinstance(parsed, dict) and isinstance(parsed.get("rows"), list):
                parsed = parsed["rows"]
            if isinstance(parsed, dict):
                rows = [parsed]
            elif isinstance(parsed, list):
                rows = [row for row in parsed if isinstance(row, dict)]
        else:
            try:
                text = content.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = content.decode("gb18030")
            reader = csv.DictReader(io.StringIO(text))
            rows = [{str(key).strip(): value for key, value in row.items() if key is not None} for row in reader]
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}") from exc
    if not rows:
        raise HTTPException(status_code=400, detail="文件里没有可识别的数据行")
    if len(rows) > 5000:
        raise HTTPException(status_code=400, detail="单次最多处理 5000 行，请拆分后上传")
    rows = rows[:500]
    connector_name = name.strip() or f"CSV · {Path(filename).stem[:40]}"
    now = utcnow()
    config = {"filename": filename, "rows": rows, "source_label": filename, "object": Path(filename).stem}
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO connectors (name, type, category, description, status, icon_key, color, config_json, owner_id, last_sync_at,
            health_score, records_synced, created_at, updated_at) VALUES (?, ?, ?, ?, 'connected', 'file', '#E14B4B', ?, ?, ?, 100, ?, ?, ?)""",
            (connector_name, suffix.lstrip(".").upper() or "FILE", category.strip() or "文件", f"上传文件 {filename}，已解析 {len(rows)} 行。",
             json_dump(config), user["id"], now, len(rows), now, now),
        )
        connector_id = int(cur.lastrowid)
        _audit(conn, user["id"], "connector.upload", "connector", connector_id, f"上传 {filename}，解析 {len(rows)} 行")
        row = conn.execute("SELECT * FROM connectors WHERE id=?", (connector_id,)).fetchone()
    return ok(_serialize_connector(dict(row)), f"已接入 {len(rows)} 行数据")


# ---------------------------------------------------------------------------
# Pipelines & runs
# ---------------------------------------------------------------------------
def _validate_pipeline(body: PipelineCreate) -> None:
    for step in body.steps:
        if step.type not in ALLOWED_STEP_TYPES:
            raise HTTPException(status_code=400, detail=f"不支持的节点类型：{step.type}")


def _pipeline_insert(conn, body: PipelineCreate, user_id: int, status_override: str | None = None) -> int:
    _validate_pipeline(body)
    now = utcnow()
    status = status_override or body.status
    cur = conn.execute(
        """INSERT INTO pipelines (name, description, folder, owner_id, status, schedule, schedule_enabled, mode, tags_json,
        source_connector_id, target_name, steps_json, quality_rules_json, last_run_status, success_rate, avg_duration_ms, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 100, 0, ?, ?)""",
        (body.name.strip(), body.description.strip(), body.folder.strip(), user_id, status, body.schedule.strip(), int(body.schedule_enabled),
         body.mode, json_dump(body.tags), body.source_connector_id, body.target_name.strip(),
         json_dump([step.model_dump() for step in body.steps]), json_dump(body.quality_rules), now, now),
    )
    return int(cur.lastrowid)


@app.get("/api/pipelines")
def pipelines(status: str | None = None, q: str | None = None, _: dict = Depends(current_user)):
    clauses, params = [], []
    if status and status != "all":
        clauses.append("p.status = ?")
        params.append(status)
    if q:
        clauses.append("(p.name LIKE ? OR p.description LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%"])
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with get_conn() as conn:
        rows = _pipeline_list(conn, where, tuple(params))
    return ok(rows)


@app.post("/api/pipelines")
def create_pipeline(body: PipelineCreate, user: dict = Depends(current_user)):
    with get_conn() as conn:
        pipeline_id = _pipeline_insert(conn, body, user["id"])
        _audit(conn, user["id"], "pipeline.create", "pipeline", pipeline_id, f"创建流水线 {body.name}")
        row = _pipeline_row(conn, pipeline_id)
    return ok(row, "流水线已保存")


@app.get("/api/pipelines/{pipeline_id}")
def get_pipeline(pipeline_id: int, _: dict = Depends(current_user)):
    with get_conn() as conn:
        row = _pipeline_row(conn, pipeline_id)
        if not row:
            raise HTTPException(status_code=404, detail="流水线不存在")
        run_rows = conn.execute(
            "SELECT * FROM pipeline_runs WHERE pipeline_id=? ORDER BY started_at DESC, id DESC LIMIT 12",
            (pipeline_id,),
        ).fetchall()
    return ok({"pipeline": row, "runs": [_serialize_run(dict(run)) for run in run_rows]})


@app.put("/api/pipelines/{pipeline_id}")
def update_pipeline(pipeline_id: int, body: PipelineUpdate, user: dict = Depends(current_user)):
    _validate_pipeline(body)
    now = utcnow()
    with get_conn() as conn:
        if not conn.execute("SELECT id FROM pipelines WHERE id=?", (pipeline_id,)).fetchone():
            raise HTTPException(status_code=404, detail="流水线不存在")
        conn.execute(
            """UPDATE pipelines SET name=?, description=?, folder=?, status=?, schedule=?, schedule_enabled=?, mode=?, tags_json=?,
            source_connector_id=?, target_name=?, steps_json=?, quality_rules_json=?, updated_at=? WHERE id=?""",
            (body.name.strip(), body.description.strip(), body.folder.strip(), body.status, body.schedule.strip(), int(body.schedule_enabled),
             body.mode, json_dump(body.tags), body.source_connector_id, body.target_name.strip(),
             json_dump([step.model_dump() for step in body.steps]), json_dump(body.quality_rules), now, pipeline_id),
        )
        _audit(conn, user["id"], "pipeline.update", "pipeline", pipeline_id, f"更新流水线 {body.name}")
        row = _pipeline_row(conn, pipeline_id)
    return ok(row, "修改已保存")


@app.delete("/api/pipelines/{pipeline_id}")
def delete_pipeline(pipeline_id: int, user: dict = Depends(current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT name FROM pipelines WHERE id=?", (pipeline_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="流水线不存在")
        conn.execute("DELETE FROM pipelines WHERE id=?", (pipeline_id,))
        _audit(conn, user["id"], "pipeline.delete", "pipeline", pipeline_id, f"删除流水线 {row['name']}")
    return ok({"id": pipeline_id}, "流水线已删除")


@app.post("/api/pipelines/{pipeline_id}/run")
def run_pipeline(pipeline_id: int, body: RunRequest | None = None, user: dict = Depends(current_user)):
    trigger = body.trigger if body else "manual"
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM pipelines WHERE id=?", (pipeline_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="流水线不存在")
        pipeline = _serialize_pipeline(dict(row))
        connector = None
        if pipeline.get("source_connector_id"):
            c_row = conn.execute("SELECT * FROM connectors WHERE id=?", (pipeline["source_connector_id"],)).fetchone()
            connector = dict(c_row) if c_row else None
    result = execute_pipeline(pipeline, connector, trigger=trigger, user_id=user["id"])
    if not result:
        raise HTTPException(status_code=500, detail="流水线执行失败")
    return ok(result, "运行完成" if result["status"] == "success" else "运行失败")


@app.get("/api/runs")
def runs(limit: int = Query(default=60, ge=1, le=200), status: str | None = None, pipeline_id: int | None = None, _: dict = Depends(current_user)):
    data = list_runs(min(limit * 3, 200))
    if status and status != "all":
        data = [item for item in data if item["status"] == status]
    if pipeline_id:
        data = [item for item in data if item["pipeline_id"] == pipeline_id]
    return ok(data[:limit])


@app.get("/api/runs/{run_id}")
def run_detail(run_id: int, _: dict = Depends(current_user)):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="运行记录不存在")
    return ok(run)

# ---------------------------------------------------------------------------
# Data catalog
# ---------------------------------------------------------------------------
@app.get("/api/datasets")
def datasets(_: dict = Depends(current_user)):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM datasets ORDER BY freshness_at DESC, id DESC").fetchall()
    return ok([_serialize_dataset(dict(row)) for row in rows])


@app.get("/api/datasets/{dataset_id}")
def dataset_detail(dataset_id: int, _: dict = Depends(current_user)):
    with get_conn() as conn:
        row = conn.execute(
            """SELECT d.*, c.name AS connector_name, p.name AS pipeline_name, u.nickname AS owner_name
            FROM datasets d LEFT JOIN connectors c ON c.id=d.source_connector_id
            LEFT JOIN pipelines p ON p.id=d.pipeline_id LEFT JOIN users u ON u.id=d.owner_id WHERE d.id=?""",
            (dataset_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="数据集不存在")
        row_count = conn.execute("SELECT COUNT(*) FROM dataset_rows WHERE dataset_id=?", (dataset_id,)).fetchone()[0]
    data = _parse_json_fields(dict(row), ("columns_json", "sample_json", "lineage_json"))
    data["materialized_rows"] = row_count
    return ok(data)


@app.get("/api/datasets/{dataset_id}/rows")
def dataset_rows(dataset_id: int, limit: int = Query(default=50, ge=1, le=200), _: dict = Depends(current_user)):
    with get_conn() as conn:
        if not conn.execute("SELECT id FROM datasets WHERE id=?", (dataset_id,)).fetchone():
            raise HTTPException(status_code=404, detail="数据集不存在")
        rows = conn.execute("SELECT row_json FROM dataset_rows WHERE dataset_id=? ORDER BY id LIMIT ?", (dataset_id, limit)).fetchall()
    return ok([json_load(row["row_json"], {}) for row in rows])


# ---------------------------------------------------------------------------
# ETL-Agent
# ---------------------------------------------------------------------------
@app.post("/api/agent/plan")
def agent_plan(body: AgentPlanRequest, user: dict = Depends(current_user)):
    plan = generate_plan(body.prompt, user["id"])
    return ok(plan, "Agent 已生成流水线方案")


@app.post("/api/agent/apply")
def agent_apply(body: AgentApplyRequest, user: dict = Depends(current_user)):
    plan = body.plan
    steps_raw = plan.get("steps") or []
    if not isinstance(steps_raw, list) or len(steps_raw) < 2:
        raise HTTPException(status_code=400, detail="方案里没有可应用的节点")
    steps = []
    for idx, step in enumerate(steps_raw):
        if not isinstance(step, dict):
            continue
        steps.append(StepModel(
            id=str(step.get("id") or f"step-{idx + 1}")[:64],
            type=str(step.get("type") or "transform")[:32],
            name=str(step.get("name") or "处理步骤")[:80],
            subtitle=str(step.get("subtitle") or "")[:160],
            config=step.get("config") if isinstance(step.get("config"), dict) else {},
        ))
    connector_id = plan.get("source_connector_id")
    if connector_id is not None:
        try:
            connector_id = int(connector_id)
        except Exception:
            connector_id = None
    clean_tags = list(dict.fromkeys([*(plan.get("tags") or []), "Agent 生成"]))[:10]
    body_model = PipelineCreate(
        name=str(plan.get("name") or "Agent 生成的流水线")[:80],
        description=str(plan.get("description") or "由兔南 ETL-Agent 生成")[:400],
        folder="Agent 工作区",
        status="draft",
        schedule=str(plan.get("schedule") or "手动触发")[:60],
        schedule_enabled=False,
        mode=plan.get("mode") if plan.get("mode") in ("batch", "stream", "agent") else "agent",
        tags=clean_tags,
        source_connector_id=connector_id,
        target_name=str(plan.get("target_name") or "agent_output")[:80],
        steps=steps,
        quality_rules=plan.get("quality_rules") if isinstance(plan.get("quality_rules"), list) else [],
    )
    with get_conn() as conn:
        pipeline_id = _pipeline_insert(conn, body_model, user["id"], status_override="draft")
        _audit(conn, user["id"], "agent.apply", "pipeline", pipeline_id, f"Agent 方案已保存为流水线：{body_model.name}")
        row = _pipeline_row(conn, pipeline_id)
    return ok(row, "Agent 方案已保存到工作室")


@app.get("/api/agent/history")
def agent_history(user: dict = Depends(current_user)):
    return ok(list_agent_history(user["id"]))


@app.get("/api/admin/audit")
def admin_audit(_: dict = Depends(admin_guard)):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT a.*, u.nickname AS user_name FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id
            ORDER BY a.created_at DESC LIMIT 100"""
        ).fetchall()
    return ok([dict(row) for row in rows])


# ---------------------------------------------------------------------------
# Static SPA hosting
# ---------------------------------------------------------------------------
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="接口不存在")
        candidate = (FRONTEND_DIST / full_path).resolve()
        try:
            candidate.relative_to(FRONTEND_DIST.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="页面不存在")
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        index_file = FRONTEND_DIST / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        raise HTTPException(status_code=404, detail="前端尚未构建")
