from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from typing import Iterable

from ..database import get_conn, json_load

DIM = 192
CJK_RE = re.compile(r"[\u4e00-\u9fff]+")
WORD_RE = re.compile(r"[a-zA-Z0-9_]+")
SPLIT_RE = re.compile(r"[。！？；;\n]+")


def tokenize(text: str) -> list[str]:
    text = (text or "").lower()
    tokens: list[str] = []
    for match in CJK_RE.findall(text):
        if len(match) == 1:
            tokens.append(match)
        else:
            tokens.extend(match[i : i + 2] for i in range(len(match) - 1))
            if len(match) >= 3:
                tokens.extend(match[i : i + 3] for i in range(len(match) - 2))
    tokens.extend(WORD_RE.findall(text))
    return tokens


def embed_text(text: str, dim: int = DIM) -> list[float]:
    vec = [0.0] * dim
    counts = Counter(tokenize(text))
    if not counts:
        return vec
    for token, count in counts.items():
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        idx = value % dim
        sign = 1.0 if ((value >> 8) & 1) else -1.0
        vec[idx] += sign * (1.0 + math.log(count))
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return max(0.0, sum(x * y for x, y in zip(a, b)))


def _parse_doc_ids(doc_ids: Iterable[int] | None) -> list[int]:
    if not doc_ids:
        return []
    result: list[int] = []
    for item in doc_ids:
        try:
            result.append(int(item))
        except (TypeError, ValueError):
            continue
    return result


def _query_entity_boost(question: str) -> dict[str, float]:
    with get_conn() as conn:
        rows = conn.execute("SELECT name, category FROM entities").fetchall()
    boost: dict[str, float] = {}
    lower_q = question.lower()
    q_tokens = set(tokenize(question))
    for row in rows:
        name = row["name"]
        name_tokens = set(tokenize(name))
        overlap = len(name_tokens & q_tokens) / max(1, len(name_tokens))
        if name.lower() in lower_q:
            boost[name] = 1.0
        elif overlap >= 0.5:
            boost[name] = round(overlap * 0.75, 3)
    return boost


def graph_context(question: str, doc_ids: list[int] | None = None, limit: int = 8) -> list[dict]:
    boosts = _query_entity_boost(question)
    names = [name for name, score in sorted(boosts.items(), key=lambda x: -x[1])[:6] if score >= 0.5]
    if not names:
        return []
    placeholders = ",".join("?" for _ in names)
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT r.id, s.name AS source, t.name AS target, r.relation_type, r.evidence,
                   r.confidence, r.kb_id, r.source_id, r.target_id
            FROM relations r
            JOIN entities s ON s.id = r.source_id
            JOIN entities t ON t.id = r.target_id
            WHERE r.status = '已确认' AND (s.name IN ({placeholders}) OR t.name IN ({placeholders}))
            ORDER BY r.confidence DESC, r.id DESC LIMIT ?
            """,
            (*names, *names, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def hybrid_retrieve(
    question: str,
    doc_ids: list[int] | None = None,
    top_k: int = 6,
) -> list[dict]:
    doc_filter = _parse_doc_ids(doc_ids)
    query_vec = embed_text(question)
    query_tokens = set(tokenize(question))
    entity_boost = _query_entity_boost(question)
    with get_conn() as conn:
        sql = """
            SELECT c.id, c.document_id, c.kb_id, c.title, c.content, c.embedding, COALESCE(e.page_no, 1) AS page_no,
                   c.chunk_type, d.name AS document_name, d.created_at
            FROM knowledge_chunks c
            JOIN documents d ON d.id = c.document_id
            LEFT JOIN doc_elements e ON e.id = c.element_id
        """
        params: list = []
        if doc_filter:
            sql += " WHERE c.document_id IN (%s)" % ",".join("?" for _ in doc_filter)
            params.extend(doc_filter)
        sql += " ORDER BY c.id DESC"
        rows = conn.execute(sql, params).fetchall()

    scored: list[dict] = []
    for row in rows:
        content = row["content"] or ""
        title = row["title"] or ""
        vec = json_load(row["embedding"], [])
        sem = cosine(query_vec, vec) if vec else cosine(query_vec, embed_text(content))
        c_tokens = set(tokenize(title + " " + content))
        overlap = len(query_tokens & c_tokens) / max(1, len(query_tokens))
        phrase_bonus = 0.0
        q_clean = re.sub(r"[？?，,。.!！\s]", "", question)
        for i in range(0, max(0, len(q_clean) - 1), 2):
            gram = q_clean[i : i + 2]
            if len(gram) == 2 and gram in content:
                phrase_bonus += 0.015
        graph_bonus = sum(entity_boost.get(name, 0) for name in entity_boost if name in content)
        graph_bonus = min(0.18, graph_bonus * 0.11)
        score = sem * 0.5 + overlap * 0.38 + min(0.15, phrase_bonus) + graph_bonus
        if title and any(tok in title for tok in query_tokens):
            score += 0.04
        item = dict(row)
        item.pop("embedding", None)
        item["score"] = round(score, 4)
        item["matched_entities"] = [name for name in entity_boost if name in title + content][:4]
        scored.append(item)

    scored.sort(key=lambda x: x["score"], reverse=True)
    # Keep the result diverse so one document does not monopolize the evidence set.
    selected: list[dict] = []
    per_doc: dict[int, int] = {}
    for item in scored:
        doc_id = item["document_id"]
        if per_doc.get(doc_id, 0) >= 2 and len(scored) > top_k:
            continue
        selected.append(item)
        per_doc[doc_id] = per_doc.get(doc_id, 0) + 1
        if len(selected) >= top_k:
            break
    if len(selected) < top_k:
        for item in scored:
            if item not in selected:
                selected.append(item)
            if len(selected) >= top_k:
                break
    for i, item in enumerate(selected, 1):
        item["code"] = f"E{i}"
    return selected


def format_evidence(items: list[dict]) -> str:
    lines: list[str] = []
    for item in items:
        lines.append(
            f"[{item['code']}] 《{item['document_name']}》第{item.get('page_no', 1)}页 · {item.get('title', '正文')}\n"
            f"{item['content']}"
        )
    return "\n\n".join(lines)


def format_graph_context(relations: list[dict]) -> str:
    return "\n".join(
        f"- {r['source']} —{r['relation_type']}→ {r['target']}（依据：{r['evidence'][:80]}）"
        for r in relations
    )


def split_sentences(text: str) -> list[str]:
    return [part.strip() for part in SPLIT_RE.split(text or "") if part.strip()]


def extractive_answer(question: str, refs: list[dict], graph_rels: list[dict] | None = None) -> str:
    if not refs:
        return "当前知识库中还没有找到足够证据。请先上传资料，或换一种更具体的问法。"
    q_tokens = set(tokenize(question))
    candidates: list[tuple[float, str, str]] = []
    for ref in refs:
        for sentence in split_sentences(ref["content"]):
            overlap = len(q_tokens & set(tokenize(sentence))) / max(1, len(q_tokens))
            if overlap > 0 or len(candidates) < 3:
                candidates.append((overlap + ref.get("score", 0), sentence, ref["code"]))
    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen: list[str] = []
    used: set[str] = set()
    for _, sentence, code in candidates:
        if sentence in used:
            continue
        used.add(sentence)
        chosen.append(f"{sentence} [{code}]")
        if len(chosen) >= 3:
            break
    answer = "\n\n".join(chosen)
    if graph_rels:
        rel_text = "；".join(
            f"{r['source']}与{r['target']}存在“{r['relation_type']}”关系" for r in graph_rels[:2]
        )
        answer += f"\n\n图谱线索：{rel_text}。"
    return answer


def search_image_by_text(hint: str, filename: str, top_k: int = 5) -> list[dict]:
    terms = " ".join(part for part in [hint, filename.replace("_", " ").replace("-", " ")] if part)
    refs = hybrid_retrieve(terms, top_k=top_k)
    for ref in refs:
        ref["image_query"] = hint or filename
    return refs
