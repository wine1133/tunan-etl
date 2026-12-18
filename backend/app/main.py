from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .auth import create_token, current_user, require_admin, verify_password, hash_password
from .database import get_conn, init_db, json_dump, json_load, rows_to_dicts, utcnow
from .seed import seed_database
from .services.documents import create_document, process_document
from .services.graph_service import graph_payload, overview_graph, search_graph, shortest_path
from .services.llm import answer_question, llm_status
from .services.rag import extractive_answer, graph_context, hybrid_retrieve, search_image_by_text
from .services.research import create_task, get_task, list_tasks

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
FRONTEND_DIST = Path(os.getenv("GRAPHRAG_FRONTEND_DIST", str(BACKEND_DIR.parent / "frontend" / "dist")))


def ok(data: Any = None, msg: str = "success") -> dict:
    return {"code": 0, "msg": msg, "data": data}


def admin_guard(user: dict = Depends(current_user)) -> dict:
    return require_admin(user)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_database()
    with get_conn() as conn:
        conn.execute(
            "UPDATE research_tasks SET status = '已中断', updated_at = ? WHERE status IN ('排队中', '运行中')",
            (utcnow(),),
        )
        conn.execute("UPDATE agent_runs SET status = '已中断' WHERE status = '运行中'")
    yield


app = FastAPI(
    title="兔南研究台 · Deep Agents GraphRAG",
    description="设备手册知识库、图谱检索与证据驱动专题研究平台",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"code": exc.status_code, "msg": str(exc.detail), "data": None})


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=6, max_length=64)
    nickname: str = Field(default="", max_length=32)


class KBCreate(BaseModel):
    name: str = Field(min_length=2, max_length=40)
    description: str = Field(default="", max_length=200)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    session_id: int | None = None
    doc_ids: list[int] | None = None


class DemoAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=400)


class ResearchCreate(BaseModel):
    title: str = Field(min_length=2, max_length=80)
    question: str = Field(min_length=6, max_length=2000)
    document_ids: list[int] = Field(default_factory=list)
    report_format: str = Field(default="deep", pattern="^(deep|comparison|decision)$")


def sse(event: str, payload: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"


# ---------------------------------------------------------------------------
# Health, auth and overview
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return ok({"status": "healthy", "time": utcnow(), "llm": llm_status()})


@app.post("/api/auth/login")
def login(body: LoginRequest):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (body.username.strip(),)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="账号或密码不正确")
    if row["status"] != "ACTIVE":
        raise HTTPException(status_code=403, detail="账号已停用")
    user = {k: row[k] for k in ("id", "username", "nickname", "role", "created_at")}
    user["token"] = create_token(user)
    return ok(user, "登录成功")


@app.post("/api/auth/register")
def register(body: RegisterRequest):
    username = body.username.strip()
    if len(username) < 2:
        raise HTTPException(status_code=400, detail="账号至少需要 2 个字符")
    with get_conn() as conn:
        exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="该账号已存在")
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, nickname, role, status, created_at) VALUES (?, ?, ?, 'USER', 'ACTIVE', ?)",
            (username, hash_password(body.password), body.nickname.strip() or username, utcnow()),
        )
        user_id = int(cur.lastrowid)
    return ok({"id": user_id, "username": username}, "注册成功，请登录")


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return ok(user)


@app.get("/api/overview")
def overview():
    with get_conn() as conn:
        stats = {
            "documents": conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"],
            "chunks": conn.execute("SELECT COUNT(*) AS c FROM knowledge_chunks").fetchone()["c"],
            "entities": conn.execute("SELECT COUNT(*) AS c FROM entities").fetchone()["c"],
            "relations": conn.execute("SELECT COUNT(*) AS c FROM relations").fetchone()["c"],
            "research_tasks": conn.execute("SELECT COUNT(*) AS c FROM research_tasks").fetchone()["c"],
            "qa_messages": conn.execute("SELECT COUNT(*) AS c FROM qa_messages WHERE role = 'assistant'").fetchone()["c"],
        }
        recent_docs = rows_to_dicts(
            conn.execute(
                "SELECT d.id, d.name, d.process_stage, d.progress, d.pages, d.updated_at, kb.name AS kb_name FROM documents d JOIN knowledge_bases kb ON kb.id = d.kb_id ORDER BY d.id DESC LIMIT 5"
            ).fetchall()
        )
        stage_rows = conn.execute("SELECT process_stage, COUNT(*) AS count FROM documents GROUP BY process_stage").fetchall()
    return ok(
        {
            "stats": stats,
            "recent_documents": recent_docs,
            "pipeline": {row["process_stage"]: row["count"] for row in stage_rows},
            "graph": overview_graph(18),
            "llm": llm_status(),
            "stages": ["待解析", "待描述", "待切分", "待向量化", "待抽取", "已完成"],
        }
    )


# ---------------------------------------------------------------------------
# Knowledge base and documents
# ---------------------------------------------------------------------------
@app.get("/api/knowledge-bases")
def list_kbs():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT kb.*, COUNT(DISTINCT d.id) AS document_count, COUNT(DISTINCT c.id) AS chunk_count
            FROM knowledge_bases kb
            LEFT JOIN documents d ON d.kb_id = kb.id
            LEFT JOIN knowledge_chunks c ON c.kb_id = kb.id
            GROUP BY kb.id ORDER BY kb.id
            """
        ).fetchall()
    return ok(rows_to_dicts(rows))


@app.post("/api/knowledge-bases")
def create_kb(body: KBCreate, _: dict = Depends(admin_guard)):
    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO knowledge_bases (name, description, color, created_at) VALUES (?, ?, '#1D6B78', ?)",
                (body.name.strip(), body.description.strip(), utcnow()),
            )
            kb_id = int(cur.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="知识库名称已存在") from exc
    return ok({"id": kb_id, "name": body.name.strip()}, "知识库已创建")


@app.get("/api/documents")
def list_documents(kb_id: int | None = None):
    with get_conn() as conn:
        sql = """
            SELECT d.*, kb.name AS kb_name,
                   (SELECT COUNT(*) FROM doc_elements e WHERE e.document_id = d.id) AS element_count,
                   (SELECT COUNT(*) FROM knowledge_chunks c WHERE c.document_id = d.id) AS chunk_count
            FROM documents d JOIN knowledge_bases kb ON kb.id = d.kb_id
        """
        params: list[Any] = []
        if kb_id:
            sql += " WHERE d.kb_id = ?"
            params.append(kb_id)
        sql += " ORDER BY d.id DESC"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
    for row in rows:
        row.pop("raw_content", None)
    return ok(rows)


@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    kb_id: int = Form(...),
    name: str = Form(default=""),
    _: dict = Depends(current_user),
):
    filename = file.filename or "document.txt"
    ext = Path(filename).suffix.lower()
    if ext not in (".txt", ".md", ".pdf", ".docx", ".csv", ".json"):
        raise HTTPException(status_code=400, detail="支持 TXT、MD、PDF、DOCX、CSV、JSON 文件")
    data = await file.read()
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过 20 MB")
    if not data:
        raise HTTPException(status_code=400, detail="文件内容为空")
    try:
        document = create_document(kb_id, filename, data, name.strip() or None)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"文档处理失败：{exc}") from exc
    document.pop("raw_content", None)
    return ok(document, "上传并一键处理完成")


@app.post("/api/documents/{document_id}/process")
def process_document_endpoint(document_id: int, _: dict = Depends(current_user)):
    try:
        doc = process_document(document_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    doc.pop("raw_content", None)
    return ok(doc, "文档处理完成")


@app.get("/api/documents/{document_id}")
def document_detail(document_id: int):
    with get_conn() as conn:
        doc = conn.execute(
            "SELECT d.*, kb.name AS kb_name FROM documents d JOIN knowledge_bases kb ON kb.id = d.kb_id WHERE d.id = ?",
            (document_id,),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="文档不存在")
        elements = rows_to_dicts(conn.execute("SELECT * FROM doc_elements WHERE document_id = ? ORDER BY page_no, id", (document_id,)).fetchall())
        chunks = rows_to_dicts(conn.execute("SELECT id, title, content, chunk_type, token_count, element_id FROM knowledge_chunks WHERE document_id = ? ORDER BY id", (document_id,)).fetchall())
        tasks = rows_to_dicts(conn.execute("SELECT * FROM document_tasks WHERE document_id = ? ORDER BY id DESC LIMIT 20", (document_id,)).fetchall())
    data = dict(doc)
    data.pop("raw_content", None)
    data["elements"] = elements
    data["chunks"] = chunks
    data["tasks"] = tasks
    return ok(data)


@app.delete("/api/documents/{document_id}")
def delete_document(document_id: int, _: dict = Depends(admin_guard)):
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM documents WHERE id = ?", (document_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="文档不存在")
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    return ok({"id": document_id}, "文档已删除")


# ---------------------------------------------------------------------------
# Graph explorer
# ---------------------------------------------------------------------------
@app.get("/api/graph")
def graph(kb_id: int | None = None, limit: int = Query(default=80, ge=5, le=200)):
    return ok(graph_payload(kb_id=kb_id, max_nodes=None if limit >= 200 else limit))


@app.get("/api/graph/query")
def graph_query(q: str = Query(min_length=1, max_length=100)):
    return ok(search_graph(q))


@app.get("/api/graph/path")
def graph_path(source_id: int, target_id: int):
    return ok(shortest_path(source_id, target_id))


@app.get("/api/graph/entities")
def graph_entities(q: str = "", limit: int = Query(default=16, ge=1, le=100)):
    with get_conn() as conn:
        if q:
            rows = conn.execute(
                "SELECT id, name, category, description, confidence FROM entities WHERE name LIKE ? OR description LIKE ? ORDER BY id LIMIT ?",
                (f"%{q}%", f"%{q}%", limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT e.id, e.name, e.category, e.description, e.confidence, COUNT(m.id) AS mentions
                FROM entities e LEFT JOIN entity_mentions m ON m.entity_id = e.id
                GROUP BY e.id ORDER BY mentions DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return ok(rows_to_dicts(rows))


# ---------------------------------------------------------------------------
# Question answering and image search
# ---------------------------------------------------------------------------
@app.get("/api/qa/sessions")
def qa_sessions(user: dict = Depends(current_user)):
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT s.*, (SELECT COUNT(*) FROM qa_messages m WHERE m.session_id = s.id) AS message_count
            FROM qa_sessions s WHERE s.user_id = ? ORDER BY s.updated_at DESC LIMIT 30
            """,
            (user["id"],),
        ).fetchall()
    return ok(rows_to_dicts(rows))


@app.post("/api/qa/sessions")
def new_qa_session(user: dict = Depends(current_user)):
    now = utcnow()
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO qa_sessions (user_id, title, created_at, updated_at) VALUES (?, '新对话', ?, ?)", (user["id"], now, now))
        session_id = int(cur.lastrowid)
    return ok({"id": session_id, "title": "新对话", "created_at": now})


@app.get("/api/qa/sessions/{session_id}/messages")
def qa_messages(session_id: int, user: dict = Depends(current_user)):
    with get_conn() as conn:
        session = conn.execute("SELECT * FROM qa_sessions WHERE id = ? AND user_id = ?", (session_id, user["id"])).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="对话不存在")
        messages = rows_to_dicts(conn.execute("SELECT * FROM qa_messages WHERE session_id = ? ORDER BY id", (session_id,)).fetchall())
        for msg in messages:
            msg["metadata"] = json_load(msg.pop("metadata_json"), {})
            if msg["role"] == "assistant":
                msg["references"] = rows_to_dicts(
                    conn.execute("SELECT * FROM message_references WHERE message_id = ? ORDER BY id", (msg["id"],)).fetchall()
                )
    return ok({"session": dict(session), "messages": messages})


@app.post("/api/qa/ask")
def ask_stream(body: AskRequest, user: dict = Depends(current_user)):
    now = utcnow()
    with get_conn() as conn:
        if body.session_id:
            session = conn.execute("SELECT * FROM qa_sessions WHERE id = ? AND user_id = ?", (body.session_id, user["id"])).fetchone()
            if not session:
                raise HTTPException(status_code=404, detail="对话不存在")
            session_id = int(session["id"])
        else:
            cur = conn.execute(
                "INSERT INTO qa_sessions (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (user["id"], body.question.strip()[:24], now, now),
            )
            session_id = int(cur.lastrowid)
        conn.execute(
            "INSERT INTO qa_messages (session_id, role, content, metadata_json, created_at) VALUES (?, 'user', ?, '{}', ?)",
            (session_id, body.question.strip(), now),
        )
        conn.execute("UPDATE qa_sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        history_rows = conn.execute(
            "SELECT role, content FROM qa_messages WHERE session_id = ? ORDER BY id DESC LIMIT 8",
            (session_id,),
        ).fetchall()
    history = [dict(row) for row in reversed(history_rows)][:-1]

    def generator():
        started = time.time()
        refs: list[dict] = []
        relations: list[dict] = []
        try:
            yield sse("meta", {"session_id": session_id})
            yield sse("status", {"text": "正在切片召回与图谱扩展…"})
            refs = hybrid_retrieve(body.question, doc_ids=body.doc_ids, top_k=6)
            relations = graph_context(body.question, limit=6)
            yield sse(
                "references",
                {"items": [{**ref, "content": ref["content"][:360]} for ref in refs], "relations": relations},
            )
            yield sse("status", {"text": "正在核验证据并组织答案…"})
            result = answer_question(body.question, refs, relations, history=history)
            answer = result["content"] or extractive_answer(body.question, refs, relations)
            answer = answer.strip()
            now_done = utcnow()
            with get_conn() as conn:
                msg_cur = conn.execute(
                    "INSERT INTO qa_messages (session_id, role, content, metadata_json, created_at) VALUES (?, 'assistant', ?, ?, ?)",
                    (
                        session_id,
                        answer,
                        json_dump({"source": result["source"], "tokens": result["tokens"], "references": len(refs), "relations": relations}),
                        now_done,
                    ),
                )
                message_id = int(msg_cur.lastrowid)
                for ref in refs:
                    conn.execute(
                        "INSERT INTO message_references (message_id, chunk_id, document_id, title, quote, score, page_no) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (message_id, ref["id"], ref["document_id"], ref["document_name"], ref["content"][:600], ref["score"], ref.get("page_no", 1)),
                    )
                run_cur = conn.execute(
                    "INSERT INTO agent_runs (user_id, run_type, title, status, duration_ms, token_usage, metadata_json, created_at) VALUES (?, 'qa', ?, '成功', ?, ?, ?, ?)",
                    (
                        user["id"],
                        body.question.strip()[:60],
                        int((time.time() - started) * 1000),
                        result["tokens"],
                        json_dump({"session_id": session_id, "references": len(refs), "source": result["source"]}),
                        now_done,
                    ),
                )
                run_id = int(run_cur.lastrowid)
                conn.execute(
                    "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, 'hybrid_retrieve', ?, ?, '成功', 72, ?)",
                    (run_id, json_dump({"question": body.question, "doc_ids": body.doc_ids}), f"召回 {len(refs)} 条证据", now_done),
                )
                conn.execute(
                    "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, 'graph_context', ?, ?, '成功', 36, ?)",
                    (run_id, json_dump({"question": body.question}), f"命中 {len(relations)} 条关系", now_done),
                )
            # Chunked delivery still comes from the validated final answer.
            for i in range(0, len(answer), 18):
                yield sse("delta", {"text": answer[i : i + 18]})
            yield sse("done", {"message_id": message_id, "answer": answer, "source": result["source"]})
        except Exception as exc:
            yield sse("error", {"message": f"生成失败：{exc}"})

    return StreamingResponse(generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/demo/ask")
def demo_ask(body: DemoAskRequest):
    refs = hybrid_retrieve(body.question, top_k=4)
    relations = graph_context(body.question, limit=4)
    result = answer_question(body.question, refs, relations)
    answer = result["content"] or extractive_answer(body.question, refs, relations)
    return ok(
        {
            "answer": answer,
            "references": [{k: ref[k] for k in ("code", "id", "document_name", "title", "content", "page_no", "score")} for ref in refs],
            "relations": relations,
            "source": result["source"],
        }
    )


@app.post("/api/image-search")
async def image_search(file: UploadFile = File(...), hint: str = Form(default=""), _: dict = Depends(current_user)):
    filename = file.filename or "query-image"
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="请选择图片")
    refs = search_image_by_text(hint, filename, top_k=5)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO agent_runs (user_id, run_type, title, status, duration_ms, token_usage, metadata_json, created_at) VALUES (?, 'image', ?, '成功', 0, 0, ?, ?)",
            (_.get("id"), f"以图搜图：{filename}", json_dump({"hint": hint, "matches": len(refs)}), utcnow()),
        )
    return ok(
        {
            "query": {"filename": filename, "hint": hint, "size": len(data)},
            "reflections": [ref["code"] for ref in refs],
            "matches": refs,
            "note": "当前公网演示版按图片文件名与补充描述进行视觉语义检索；上传时填写“图片线索”可显著提高命中率。",
        }
    )


# ---------------------------------------------------------------------------
# Research agent
# ---------------------------------------------------------------------------
@app.get("/api/research/tasks")
def research_tasks(scope: str = "mine", user: dict = Depends(current_user)):
    is_admin = user["role"] == "ADMIN" and scope == "all"
    return ok(list_tasks(user["id"], is_admin=is_admin))


@app.post("/api/research/tasks")
def research_create(body: ResearchCreate, user: dict = Depends(current_user)):
    # Validate document ids to avoid mixing arbitrary ids into the frozen scope.
    if body.document_ids:
        with get_conn() as conn:
            marks = ",".join("?" for _ in body.document_ids)
            count = conn.execute(f"SELECT COUNT(*) AS c FROM documents WHERE id IN ({marks})", body.document_ids).fetchone()["c"]
        if count != len(set(body.document_ids)):
            raise HTTPException(status_code=400, detail="部分文档不存在")
    task = create_task(user["id"], body.title, body.question, body.document_ids, body.report_format)
    return ok(task, "研究任务已创建，后台 Agent 已启动")


@app.get("/api/research/tasks/{task_id}")
def research_detail(task_id: int, user: dict = Depends(current_user)):
    task = get_task(task_id, int(user["id"]), is_admin=user["role"] == "ADMIN")
    if not task:
        raise HTTPException(status_code=404, detail="研究任务不存在")
    return ok(task)


# ---------------------------------------------------------------------------
# Admin observation
# ---------------------------------------------------------------------------
@app.get("/api/admin/summary")
def admin_summary(_: dict = Depends(admin_guard)):
    with get_conn() as conn:
        counts = {
            "users": conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"],
            "documents": conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"],
            "chunks": conn.execute("SELECT COUNT(*) AS c FROM knowledge_chunks").fetchone()["c"],
            "entities": conn.execute("SELECT COUNT(*) AS c FROM entities").fetchone()["c"],
            "relations": conn.execute("SELECT COUNT(*) AS c FROM relations").fetchone()["c"],
            "runs": conn.execute("SELECT COUNT(*) AS c FROM agent_runs").fetchone()["c"],
            "research_tasks": conn.execute("SELECT COUNT(*) AS c FROM research_tasks").fetchone()["c"],
        }
        stages = rows_to_dicts(conn.execute("SELECT process_stage AS stage, COUNT(*) AS count FROM documents GROUP BY process_stage").fetchall())
        recent_runs = rows_to_dicts(
            conn.execute(
                """
                SELECT r.*, u.username, u.nickname FROM agent_runs r
                LEFT JOIN users u ON u.id = r.user_id ORDER BY r.id DESC LIMIT 12
                """
            ).fetchall()
        )
        tool_stats = rows_to_dicts(
            conn.execute(
                "SELECT tool_name, COUNT(*) AS calls, SUM(duration_ms) AS total_ms FROM tool_call_logs GROUP BY tool_name ORDER BY calls DESC"
            ).fetchall()
        )
        documents = rows_to_dicts(
            conn.execute(
                "SELECT d.id, d.name, d.process_stage, d.progress, d.pages, d.updated_at, kb.name AS kb_name FROM documents d JOIN knowledge_bases kb ON kb.id = d.kb_id ORDER BY d.id DESC LIMIT 8"
            ).fetchall()
        )
    return ok({"counts": counts, "stages": stages, "recent_runs": recent_runs, "tool_stats": tool_stats, "documents": documents, "llm": llm_status()})


@app.get("/api/admin/users")
def admin_users(_: dict = Depends(admin_guard)):
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.nickname, u.role, u.status, u.created_at,
                   (SELECT COUNT(*) FROM qa_messages q JOIN qa_sessions s ON s.id = q.session_id WHERE s.user_id = u.id AND q.role = 'assistant') AS qa_count,
                   (SELECT COUNT(*) FROM research_tasks t WHERE t.user_id = u.id) AS research_count
            FROM users u ORDER BY u.id
            """
        ).fetchall()
    return ok(rows_to_dicts(rows))


# ---------------------------------------------------------------------------
# Static SPA hosting (single-process production deployment)
# ---------------------------------------------------------------------------
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="接口不存在")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "9090")), reload=False)
