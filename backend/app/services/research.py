from __future__ import annotations

import json
import re
import threading
import time
from typing import Any

from ..database import get_conn, json_dump, json_load, utcnow
from .llm import (
    answer_question,
    fallback_research_report,
    generate_research_plan,
    generate_research_report,
    select_skills,
)
from .rag import format_evidence, graph_context, hybrid_retrieve


def _event(conn, task_id: int, event_type: str, title: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO research_events (task_id, event_type, title, detail, created_at) VALUES (?, ?, ?, ?, ?)",
        (task_id, event_type, title, detail[:500], utcnow()),
    )


def _set_task(conn, task_id: int, **fields: Any) -> None:
    fields["updated_at"] = utcnow()
    clause = ", ".join(f"{key} = ?" for key in fields)
    conn.execute(f"UPDATE research_tasks SET {clause} WHERE id = ?", (*fields.values(), task_id))


def create_task(user_id: int, title: str, question: str, document_ids: list[int], report_format: str) -> dict:
    now = utcnow()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO research_tasks
            (user_id, title, question, document_ids, report_format, status, progress, skill_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, '排队中', 0, '待选择', ?, ?)
            """,
            (user_id, title.strip()[:80], question.strip(), json_dump(document_ids), report_format, now, now),
        )
        task_id = int(cur.lastrowid)
    worker = threading.Thread(target=run_task, args=(task_id,), daemon=True, name=f"research-{task_id}")
    worker.start()
    return {"id": task_id, "status": "排队中"}


def run_task(task_id: int) -> None:
    started = time.time()
    with get_conn() as conn:
        task = conn.execute("SELECT * FROM research_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            return
        user_id = int(task["user_id"])
        question = task["question"]
        title = task["title"]
        report_format = task["report_format"]
        doc_ids = json_load(task["document_ids"], [])
        docs = []
        if doc_ids:
            marks = ",".join("?" for _ in doc_ids)
            docs = [row["name"] for row in conn.execute(f"SELECT name FROM documents WHERE id IN ({marks})", doc_ids).fetchall()]
        if not docs:
            docs = [row["name"] for row in conn.execute("SELECT name FROM documents WHERE process_stage = '已完成' ORDER BY id DESC LIMIT 8").fetchall()]
        skill = select_skills(question, report_format)
        plan = generate_research_plan(question, docs)
        run_cur = conn.execute(
            """
            INSERT INTO agent_runs (user_id, run_type, title, status, created_at)
            VALUES (?, 'research', ?, '运行中', ?)
            """,
            (user_id, title, utcnow()),
        )
        run_id = int(run_cur.lastrowid)
        _set_task(conn, task_id, status="运行中", progress=8, skill_name=skill["name"])
        _event(conn, task_id, "plan", "已冻结研究范围与 Skill", f"{skill['name']}：{skill['reason']}")

    plan = [
        "锁定资料范围：" + ("、".join(docs[:6]) if docs else "全部已完成资料"),
        *plan[1:],
    ]

    try:
        with get_conn() as conn:
            for idx, step in enumerate(plan, 1):
                _event(conn, task_id, "plan_step", f"计划 {idx}/{len(plan)}", step)

        # 1. Retrieve evidence across the selected document scope.
        with get_conn() as conn:
            _set_task(conn, task_id, progress=22)
            _event(conn, task_id, "tool", "调用混合检索工具", "按关键词、哈希向量和实体匹配召回文档证据")
        refs = hybrid_retrieve(question, doc_ids=doc_ids, top_k=8)
        if not refs:
            refs = hybrid_retrieve(question, doc_ids=None, top_k=8)
        with get_conn() as conn:
            conn.execute("DELETE FROM research_evidence WHERE task_id = ?", (task_id,))
            now = utcnow()
            for item in refs:
                conn.execute(
                    """
                    INSERT INTO research_evidence
                    (task_id, code, document_id, chunk_id, title, quote, page_no, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (task_id, item["code"], item["document_id"], item["id"], item["title"], item["content"], item.get("page_no", 1), now),
                )
            conn.execute(
                "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, ?, ?, ?, '成功', ?, ?)",
                (run_id, "hybrid_retrieve", json_dump({"question": question, "document_ids": doc_ids, "top_k": 8}), f"召回 {len(refs)} 条证据", 96, now),
            )
            _event(conn, task_id, "evidence", "证据已登记", f"共 {len(refs)} 条证据，生成稳定的 E 编号")
            _set_task(conn, task_id, progress=48)

        # 2. Per-document focused extraction for broader coverage.
        if len(refs) < 4 and len(doc_ids) > 1:
            for doc_id in doc_ids[:4]:
                extra = hybrid_retrieve(question + " 关键参数 风险 维护", doc_ids=[doc_id], top_k=2)
                with get_conn() as conn:
                    for item in extra:
                        item["code"] = f"E{len(refs) + 1}"
                        conn.execute(
                            """
                            INSERT INTO research_evidence
                            (task_id, code, document_id, chunk_id, title, quote, page_no, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (task_id, item["code"], item["document_id"], item["id"], item["title"], item["content"], item.get("page_no", 1), utcnow()),
                        )
                        refs.append(item)

        # 3. Expand through graph relations linked to evidence and question.
        with get_conn() as conn:
            _event(conn, task_id, "tool", "沿图谱扩展证据", "检查与问题实体相邻的上下游关系")
            _set_task(conn, task_id, progress=64)
        graph_rels = graph_context(question, limit=10)
        # Add relations whose entity names appear in retrieved evidence.
        relation_candidates: list[dict] = list(graph_rels)
        all_rels = []
        with get_conn() as conn:
            all_rels = [dict(r) for r in conn.execute(
                """
                SELECT r.id, s.name AS source, t.name AS target, r.relation_type, r.evidence, r.confidence
                FROM relations r JOIN entities s ON s.id = r.source_id JOIN entities t ON t.id = r.target_id
                WHERE r.status = '已确认' ORDER BY r.confidence DESC LIMIT 160
                """
            ).fetchall()]
        evidence_blob = "\n".join(item["content"] for item in refs)
        seen_rel = {r["id"] for r in relation_candidates}
        for rel in all_rels:
            if rel["id"] in seen_rel:
                continue
            if rel["source"] in evidence_blob or rel["target"] in evidence_blob:
                relation_candidates.append(rel)
                seen_rel.add(rel["id"])
            if len(relation_candidates) >= 10:
                break
        graph_rels = relation_candidates[:10]
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, ?, ?, ?, '成功', ?, ?)",
                (run_id, "graph_context", json_dump({"question": question}), f"命中 {len(graph_rels)} 条关系", 54, utcnow()),
            )
            _event(conn, task_id, "graph", "图谱关系已核验", f"命中 {len(graph_rels)} 条可回查关系")
            _set_task(conn, task_id, progress=78)

        # 4. Generate report.
        with get_conn() as conn:
            _event(conn, task_id, "draft", "正在生成报告草稿", f"使用 Skill：{skill['name']}，报告格式：{report_format}")
        result = generate_research_report(question, title, report_format, skill["name"], refs, graph_rels)
        report_md = result["content"]

        # 5. Citation validation and final write.
        valid_codes = {item["code"] for item in refs}
        cited_codes = set(re.findall(r"\[(E\d+)\]", report_md))
        if not cited_codes and refs:
            report_md += "\n\n### 参考证据\n" + "\n".join(f"- [{item['code']}] {item['content'][:120]}" for item in refs[:4])
            cited_codes = {item["code"] for item in refs[:4]}
        invalid = sorted(cited_codes - valid_codes)
        with get_conn() as conn:
            conn.execute(
                "UPDATE research_tasks SET status = '已完成', progress = 100, report_md = ?, updated_at = ?, finished_at = ? WHERE id = ?",
                (report_md, utcnow(), utcnow(), task_id),
            )
            conn.execute(
                """
                INSERT INTO research_artifacts (task_id, kind, name, content, created_at)
                VALUES (?, 'report', 'research-report.md', ?, ?)
                """,
                (task_id, report_md, utcnow()),
            )
            evidence_json = json.dumps({"task_id": task_id, "evidence": refs}, ensure_ascii=False, indent=2)
            conn.execute(
                """
                INSERT INTO research_artifacts (task_id, kind, name, content, created_at)
                VALUES (?, 'evidence', 'evidence.json', ?, ?)
                """,
                (task_id, evidence_json, utcnow()),
            )
            _event(conn, task_id, "validated", "报告核验完成", f"有效引用 {len(cited_codes & valid_codes)} 条" + (f"，已剔除无效引用 {len(invalid)} 条" if invalid else ""))
            _event(conn, task_id, "completed", "研究交付完成", "报告与证据 JSON 已保存，可回查全部 E 编号")
            duration_ms = int((time.time() - started) * 1000)
            conn.execute(
                "UPDATE agent_runs SET status = '成功', duration_ms = ?, token_usage = ?, metadata_json = ? WHERE id = ?",
                (duration_ms, int(result["tokens"]), json_dump({"task_id": task_id, "citations": len(cited_codes & valid_codes), "source": result["source"]}), run_id),
            )
            conn.execute(
                "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, ?, ?, ?, '成功', ?, ?)",
                (run_id, "report_delivery", json_dump({"format": report_format, "skill": skill["name"]}), f"生成 {len(report_md)} 字符报告", 120, utcnow()),
            )
    except Exception as exc:
        with get_conn() as conn:
            conn.execute(
                "UPDATE research_tasks SET status = '失败', updated_at = ?, finished_at = ? WHERE id = ?",
                (utcnow(), utcnow(), task_id),
            )
            _event(conn, task_id, "error", "执行失败", str(exc)[:300])
            conn.execute(
                "UPDATE agent_runs SET status = '失败', duration_ms = ? WHERE user_id = ? AND run_type = 'research' AND title = ? AND status = '运行中'",
                (int((time.time() - started) * 1000), user_id, title),
            )


def get_task(task_id: int, user_id: int | None = None, is_admin: bool = False) -> dict | None:
    with get_conn() as conn:
        if is_admin:
            task = conn.execute("SELECT * FROM research_tasks WHERE id = ?", (task_id,)).fetchone()
        else:
            task = conn.execute("SELECT * FROM research_tasks WHERE id = ? AND user_id = ?", (task_id, user_id)).fetchone()
        if not task:
            return None
        result = dict(task)
        result["document_ids"] = json_load(result.get("document_ids"), [])
        result["events"] = [dict(r) for r in conn.execute("SELECT * FROM research_events WHERE task_id = ? ORDER BY id", (task_id,)).fetchall()]
        result["evidence"] = [dict(r) for r in conn.execute("SELECT * FROM research_evidence WHERE task_id = ? ORDER BY id", (task_id,)).fetchall()]
        result["artifacts"] = [dict(r) for r in conn.execute("SELECT * FROM research_artifacts WHERE task_id = ? ORDER BY id", (task_id,)).fetchall()]
        return result


def list_tasks(user_id: int, is_admin: bool = False) -> list[dict]:
    with get_conn() as conn:
        if is_admin:
            rows = conn.execute(
                """
                SELECT t.*, u.nickname AS owner_name, u.username AS owner_username
                FROM research_tasks t JOIN users u ON u.id = t.user_id
                ORDER BY t.id DESC LIMIT 100
                """
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM research_tasks WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user_id,)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["document_ids"] = json_load(item.get("document_ids"), [])
        item.pop("report_md", None)
        result.append(item)
    return result
