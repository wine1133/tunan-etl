from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

from ..database import get_conn, json_dump, utcnow
from .rag import embed_text, tokenize

ENTITY_LIBRARY: dict[str, tuple[str, str]] = {
    # 设备
    "离心泵": ("设备", "依靠叶轮旋转输送液体的旋转动力设备"),
    "电机": ("设备", "为泵、主轴或其他执行机构提供动力的驱动装置"),
    "数控加工中心": ("设备", "由数控系统控制、可自动完成多工序加工的机床"),
    "螺杆空压机": ("设备", "通过螺杆转子压缩空气的连续供气设备"),
    "低压配电柜": ("设备", "用于低压配电、保护、计量与控制的成套设备"),
    "冷却系统": ("系统", "为设备带走加工或运行热量的循环系统"),
    "润滑系统": ("系统", "向摩擦副持续供给润滑介质的系统"),
    "液压系统": ("系统", "以压力油传递动力和控制动作的系统"),
    "变频器": ("设备", "调节电机供电频率与转速的电力控制装置"),
    # 部件
    "泵体": ("部件", "离心泵承压并引导液流的外壳"),
    "叶轮": ("部件", "离心泵中把机械能转换为液体能量的核心旋转部件"),
    "机械密封": ("部件", "防止泵轴与泵体之间介质泄漏的轴向密封组件"),
    "轴承": ("部件", "支撑转轴并承受载荷的精密部件"),
    "联轴器": ("部件", "连接电机轴与泵轴并传递转矩的部件"),
    "主轴": ("部件", "加工中心带动刀具旋转的核心轴系"),
    "刀具": ("部件", "直接参与切削的加工工具"),
    "刀柄": ("部件", "连接刀具与主轴锥孔的接口部件"),
    "导轨": ("部件", "为运动部件提供导向和支撑的精密部件"),
    "滚珠丝杠": ("部件", "把旋转运动转换为精密直线运动的传动部件"),
    "伺服驱动器": ("部件", "控制伺服电机位置、速度和转矩的驱动装置"),
    "数控系统": ("部件", "解析程序并协调机床各轴运动的控制系统"),
    "螺杆主机": ("部件", "由一对啮合螺杆转子完成压缩的核心部件"),
    "油气分离器": ("部件", "分离压缩空气中润滑油雾的容器与滤芯组件"),
    "空气滤清器": ("部件", "过滤进入空压机空气粉尘的进气部件"),
    "油过滤器": ("部件", "过滤润滑油中颗粒污染物的部件"),
    "安全阀": ("部件", "超压时自动开启泄压的安全保护装置"),
    "压力传感器": ("部件", "测量压力并输出电信号的检测元件"),
    "温度传感器": ("部件", "测量温度并输出电信号的检测元件"),
    "接地系统": ("部件", "将设备金属外壳与大地可靠连接的防触电系统"),
    "急停按钮": ("部件", "发生危险时立即切断设备危险运动的按钮"),
    "断路器": ("部件", "在过载或短路时自动分断电路的开关保护器件"),
    "接触器": ("部件", "用于频繁接通和分断主电路的电磁开关"),
    "过滤器": ("部件", "去除流体中杂质的净化部件"),
    # 现象
    "振动": ("现象", "旋转设备运行中出现的周期性或随机机械振荡"),
    "异常噪声": ("现象", "设备运行中出现的金属摩擦、冲击或啸叫等异常声音"),
    "泄漏": ("现象", "介质从密封面、管接头或壳体不正常逸出的现象"),
    "过热": ("现象", "部件温度超过允许范围并可能造成损伤的状态"),
    "压力不足": ("现象", "系统出口压力低于工艺或设备要求的状态"),
    "温度过高": ("现象", "运行温度超过规定上限的状态"),
    "轴承磨损": ("现象", "轴承滚动体或滚道因疲劳、污染、润滑不良而损伤"),
    "密封失效": ("现象", "机械密封或静密封无法继续阻止介质泄漏"),
    "气蚀": ("现象", "泵入口压力过低使液体汽化并冲击叶轮的异常"),
    "电流异常": ("现象", "电机运行电流明显偏离额定值或发生波动"),
    "绝缘下降": ("现象", "电气回路绝缘电阻低于安全限值"),
    # 动作
    "点检": ("动作", "按规定路线和周期对设备状态进行检查"),
    "润滑": ("动作", "按周期补充或更换润滑介质以降低摩擦磨损"),
    "紧固": ("动作", "按规定扭矩固定连接件并防止松动"),
    "更换": ("动作", "将达到寿命或损坏的部件替换为合格备件"),
    "清洗": ("动作", "清除部件表面或流道内的污垢与沉积物"),
    "校准": ("动作", "对照标准修正仪表或传感器偏差"),
    "停机": ("动作", "停止设备运行并执行安全隔离"),
    "检修": ("动作", "对设备进行计划性或故障后的检查与修复"),
    "巡检": ("动作", "对设备、仪表和环境进行周期性巡视检查"),
    "清洁": ("动作", "保持设备与作业环境无粉尘、油污和杂物"),
    "调整": ("动作", "按工艺或装配要求修正间隙、位置和参数"),
    "检测": ("动作", "使用仪器或方法测量设备状态量"),
    "断电挂牌": ("动作", "切断能源并上锁挂牌，防止检修期间误启动"),
    # 参数与规范
    "压力": ("参数", "流体或系统单位面积上的作用力"),
    "温度": ("参数", "设备、介质或环境的热状态量"),
    "转速": ("参数", "旋转部件每分钟转数"),
    "振动速度": ("参数", "用于评价旋转机械振动强度的速度有效值"),
    "电流": ("参数", "电机或回路运行时流过的电流值"),
    "油位": ("参数", "润滑系统油箱或油标中的润滑油高度"),
    "绝缘电阻": ("参数", "电气回路或设备绝缘性能的测量值"),
    "轴承温度": ("参数", "轴承外圈或回油位置测得的温度"),
    "排气温度": ("参数", "空压机压缩后排出气体的温度"),
    "出口压力": ("参数", "泵或空压机出口处测得的压力"),
    "维护周期": ("规范", "设备保养、检查或更换所规定的间隔时间"),
    "安全操作规程": ("规范", "保障人员与设备安全的标准作业程序"),
    "故障诊断": ("方法", "根据现象、参数和证据定位故障原因的过程"),
    "应急预案": ("规范", "发生异常或事故时采取的处置流程"),
    "个人防护": ("规范", "作业人员佩戴防护用品以避免伤害的措施"),
    "润滑油": ("物料", "用于降低摩擦、冷却和防锈的油品"),
    "冷却液": ("物料", "加工过程中用于冷却和冲洗切屑的液体"),
    "密封件": ("物料", "用于防止介质泄漏的垫片、O 形圈等零件"),
}

RELATION_WORDS: list[tuple[tuple[str, ...], str]] = [
    (("导致", "引起", "造成", "引发", "从而"), "导致"),
    (("包括", "包含", "组成", "分为", "由"), "包括"),
    (("检测", "监测", "测量", "检查", "点检", "巡检"), "检测"),
    (("更换", "清洗", "润滑", "紧固", "校准", "调整", "清洁"), "维护"),
    (("连接", "安装", "固定", "支撑"), "连接"),
    (("控制", "驱动", "调节"), "控制"),
    (("防止", "避免"), "防止"),
    (("超过", "低于", "大于", "小于", "达到"), "判定阈值"),
]

KNOWN_NAMES = sorted(ENTITY_LIBRARY.keys(), key=len, reverse=True)


def _decode_bytes(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_text_from_upload(filename: str, data: bytes) -> tuple[str, int]:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        parts: list[str] = []
        for idx, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            parts.append(f"## 第 {idx} 页\n{text}")
        return "\n\n".join(parts), max(1, len(reader.pages))
    if suffix == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append("| " + " | ".join(cell.text.strip() for cell in row.cells) + " |")
        return "\n\n".join(parts), 1
    return _decode_bytes(data), 1


def extract_elements(content: str) -> list[dict[str, Any]]:
    content = (content or "").replace("\r\n", "\n").replace("\r", "\n")
    if not content.strip():
        return []
    sections = re.split(r"(?m)^##\s*第\s*(\d+)\s*页\s*$", content)
    page_blocks: list[tuple[int, str]] = []
    if len(sections) > 1:
        prefix = sections[0].strip()
        if prefix:
            page_blocks.append((1, prefix))
        i = 1
        while i + 1 < len(sections):
            try:
                page_no = int(sections[i])
            except ValueError:
                page_no = 1
            page_blocks.append((page_no, sections[i + 1]))
            i += 2
    else:
        page_blocks = [(1, content)]

    elements: list[dict[str, Any]] = []
    for page_no, block in page_blocks:
        current_title = ""
        current_lines: list[str] = []
        current_type = "text"

        def flush() -> None:
            nonlocal current_lines, current_type, current_title
            text = "\n".join(line for line in current_lines if line.strip()).strip()
            if text:
                title = current_title or text[:26].replace("\n", " ")
                elements.append(
                    {
                        "element_type": current_type,
                        "title": title[:60],
                        "content": text,
                        "page_no": page_no,
                    }
                )
            current_lines = []
            current_type = "text"

        for raw_line in block.split("\n"):
            line = raw_line.strip()
            if not line:
                if current_lines and sum(len(x) for x in current_lines) > 220:
                    flush()
                continue
            heading = re.match(r"^#{1,4}\s+(.+)$", line)
            if heading:
                flush()
                current_title = heading.group(1).strip().strip("# ")
                current_lines = [current_title]
                continue
            if line.startswith("|") and line.endswith("|"):
                if current_type != "table":
                    flush()
                    current_type = "table"
                current_lines.append(line)
                continue
            if current_lines and sum(len(x) for x in current_lines) + len(line) > 520:
                flush()
            current_lines.append(line)
        flush()
    return elements


def _split_long_text(text: str, max_chars: int = 420, overlap: int = 60) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        if end < len(text):
            cut = max(text.rfind("。", start, end), text.rfind("\n", start, end), text.rfind("；", start, end))
            if cut > start + max_chars // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [chunk for chunk in chunks if chunk]


def replace_document_chunks(conn, document_id: int, kb_id: int, elements: list[dict]) -> list[int]:
    conn.execute("DELETE FROM knowledge_chunks WHERE document_id = ?", (document_id,))
    chunk_ids: list[int] = []
    now = utcnow()
    for element in elements:
        for text in _split_long_text(element["content"]):
            vec = json_dump(embed_text(element["title"] + " " + text))
            cur = conn.execute(
                """
                INSERT INTO knowledge_chunks
                (document_id, kb_id, element_id, chunk_type, title, content, token_count, embedding, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    kb_id,
                    element.get("id"),
                    element.get("element_type", "text"),
                    element.get("title", ""),
                    text,
                    len(tokenize(text)),
                    vec,
                    now,
                ),
            )
            chunk_ids.append(int(cur.lastrowid))
    return chunk_ids


def _ensure_entity(conn, kb_id: int, name: str, description: str = "", confidence: float = 0.82) -> int:
    category, default_desc = ENTITY_LIBRARY.get(name, ("概念", f"从资料中抽取的知识实体：{name}"))
    description = description or default_desc
    conn.execute(
        """
        INSERT INTO entities (kb_id, name, category, description, confidence, status, created_at)
        VALUES (?, ?, ?, ?, ?, '已确认', ?)
        ON CONFLICT(kb_id, name) DO UPDATE SET
            description = CASE WHEN length(excluded.description) > length(entities.description)
                               THEN excluded.description ELSE entities.description END,
            confidence = MAX(entities.confidence, excluded.confidence)
        """,
        (kb_id, name, category, description[:280], confidence, utcnow()),
    )
    row = conn.execute("SELECT id FROM entities WHERE kb_id = ? AND name = ?", (kb_id, name)).fetchone()
    return int(row["id"])


def _infer_relation_type(sentence: str) -> str:
    for words, label in RELATION_WORDS:
        if any(word in sentence for word in words):
            return label
    return "关联"


def extract_graph_from_text(conn, kb_id: int, document_id: int, chunk_id: int, text: str) -> tuple[int, int]:
    entities_found: set[str] = set()
    relations_found = 0
    sentences = [s.strip() for s in re.split(r"[。！？；;\n]+", text) if s.strip()]

    # Discover extra quoted or key-value style terms that are not in the fixed library.
    for quoted in re.findall(r"[“\"《]([^”\"》]{2,14})[”\"》]", text):
        cleaned = quoted.strip(" ：:，,。")
        if cleaned and not any(ch.isdigit() for ch in cleaned) and cleaned not in ENTITY_LIBRARY:
            if len(re.findall(r"[\u4e00-\u9fff]", cleaned)) >= 2:
                ENTITY_LIBRARY.setdefault(cleaned, ("概念", f"由资料语义识别出的专业概念：{cleaned}"))

    for sentence in sentences:
        found = [name for name in KNOWN_NAMES if name in sentence]
        # Remove duplicates caused by containment (e.g. 温度 and 轴承温度 are both useful, so keep both).
        found = list(dict.fromkeys(found))[:5]
        if not found:
            continue
        for name in found:
            entities_found.add(name)
        relation_type = _infer_relation_type(sentence)
        for idx, source_name in enumerate(found):
            for target_name in found[idx + 1 : idx + 3]:
                if source_name == target_name:
                    continue
                source_id = _ensure_entity(conn, kb_id, source_name)
                target_id = _ensure_entity(conn, kb_id, target_name)
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO relations
                    (kb_id, source_id, target_id, relation_type, evidence, confidence, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, '已确认', ?)
                    """,
                    (kb_id, source_id, target_id, relation_type, sentence[:240], 0.8, utcnow()),
                )
                if cur.rowcount:
                    relations_found += 1

    now = utcnow()
    for name in entities_found:
        entity_id = _ensure_entity(conn, kb_id, name)
        conn.execute(
            "INSERT INTO entity_mentions (entity_id, document_id, chunk_id, quote, created_at) VALUES (?, ?, ?, ?, ?)",
            (entity_id, document_id, chunk_id, text[:220], now),
        )
    return len(entities_found), relations_found


def _record_task(conn, document_id: int, stage: str, status: str, message: str = "") -> None:
    now = utcnow()
    conn.execute(
        "INSERT INTO document_tasks (document_id, stage, status, message, created_at, finished_at) VALUES (?, ?, ?, ?, ?, ?)",
        (document_id, stage, status, message, now, now if status in ("成功", "失败") else None),
    )


def process_document(document_id: int) -> dict:
    with get_conn() as conn:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        if not doc:
            raise ValueError("文档不存在")
        kb_id = doc["kb_id"]
        try:
            conn.execute("UPDATE documents SET process_stage = '待解析', progress = 5, updated_at = ? WHERE id = ?", (utcnow(), document_id))
            _record_task(conn, document_id, "解析", "成功", "已读取原始内容")

            raw_content = doc["raw_content"] or ""
            if not raw_content.strip():
                raise ValueError("文档内容为空，无法处理")
            conn.execute("DELETE FROM doc_elements WHERE document_id = ?", (document_id,))
            elements = extract_elements(raw_content)
            now = utcnow()
            for item in elements:
                cur = conn.execute(
                    "INSERT INTO doc_elements (document_id, element_type, title, content, page_no, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (document_id, item["element_type"], item["title"], item["content"], item["page_no"], now),
                )
                item["id"] = int(cur.lastrowid)
            conn.execute("UPDATE documents SET process_stage = '待描述', progress = 24, updated_at = ? WHERE id = ?", (utcnow(), document_id))
            _record_task(conn, document_id, "解析", "成功", f"生成 {len(elements)} 个页面元素")

            description_count = sum(1 for e in elements if e["element_type"] in ("table", "image"))
            conn.execute("UPDATE documents SET process_stage = '待切分', progress = 38, updated_at = ? WHERE id = ?", (utcnow(), document_id))
            _record_task(conn, document_id, "描述", "成功", f"识别 {description_count} 个表格或图片元素")

            chunk_ids = replace_document_chunks(conn, document_id, kb_id, elements)
            conn.execute("UPDATE documents SET process_stage = '待向量化', progress = 58, updated_at = ? WHERE id = ?", (utcnow(), document_id))
            _record_task(conn, document_id, "切分", "成功", f"生成 {len(chunk_ids)} 个知识片段")

            # Vectors are generated during chunk insertion; this stage is explicit for auditability.
            conn.execute("UPDATE documents SET process_stage = '待抽取', progress = 75, updated_at = ? WHERE id = ?", (utcnow(), document_id))
            _record_task(conn, document_id, "向量化", "成功", "已写入 192 维混合检索向量")

            chunk_rows = conn.execute(
                "SELECT id, title, content FROM knowledge_chunks WHERE document_id = ? ORDER BY id",
                (document_id,),
            ).fetchall()
            total_entities = 0
            total_relations = 0
            for chunk in chunk_rows:
                e_count, r_count = extract_graph_from_text(
                    conn, kb_id, document_id, int(chunk["id"]), chunk["title"] + "\n" + chunk["content"]
                )
                total_entities += e_count
                total_relations += r_count
            summary_source = elements[0]["content"] if elements else raw_content
            summary = re.sub(r"\s+", " ", summary_source).strip()[:180]
            conn.execute(
                """
                UPDATE documents SET process_stage = '已完成', progress = 100, summary = ?,
                    pages = MAX(1, ?), updated_at = ? WHERE id = ?
                """,
                (summary, max(e["page_no"] for e in elements) if elements else 1, utcnow(), document_id),
            )
            _record_task(conn, document_id, "抽取", "成功", f"确认 {total_entities} 个实体提及，新增 {total_relations} 条关系")
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
            return dict(row)
        except Exception as exc:
            conn.execute(
                "UPDATE documents SET process_stage = '处理失败', updated_at = ? WHERE id = ?",
                (utcnow(), document_id),
            )
            _record_task(conn, document_id, doc["process_stage"] or "处理", "失败", str(exc)[:300])
            raise


def create_document(kb_id: int, filename: str, data: bytes, name: str | None = None) -> dict:
    content, pages = extract_text_from_upload(filename, data)
    now = utcnow()
    ext = Path(filename).suffix.lower().replace(".", "").upper() or "TXT"
    with get_conn() as conn:
        kb = conn.execute("SELECT id FROM knowledge_bases WHERE id = ?", (kb_id,)).fetchone()
        if not kb:
            raise ValueError("知识库不存在")
        cur = conn.execute(
            """
            INSERT INTO documents
            (kb_id, name, filename, file_type, size, pages, process_stage, progress, summary, raw_content, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, '待解析', 0, '', ?, ?, ?)
            """,
            (kb_id, name or Path(filename).stem, filename, ext, len(data), pages, content, now, now),
        )
        doc_id = int(cur.lastrowid)
    return process_document(doc_id)


def ingest_structured_document(
    kb_id: int,
    name: str,
    filename: str,
    pages: list[dict[str, Any]],
    summary: str,
    file_type: str = "MD",
    process_graph: bool = True,
) -> int:
    now = utcnow()
    raw = "\n\n".join(f"## 第 {page['page']} 页\n{page['content']}" for page in pages)
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents
            (kb_id, name, filename, file_type, size, pages, process_stage, progress, summary, raw_content, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, '待描述', 20, ?, ?, ?, ?)
            """,
            (kb_id, name, filename, file_type, len(raw.encode("utf-8")), len(pages), summary, raw, now, now),
        )
        doc_id = int(cur.lastrowid)
        elements: list[dict[str, Any]] = []
        for page in pages:
            for block in page.get("elements", []):
                cur_e = conn.execute(
                    "INSERT INTO doc_elements (document_id, element_type, title, content, page_no, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (doc_id, block.get("type", "text"), block["title"], block["content"], page["page"], now),
                )
                elements.append(
                    {
                        "id": int(cur_e.lastrowid),
                        "element_type": block.get("type", "text"),
                        "title": block["title"],
                        "content": block["content"],
                        "page_no": page["page"],
                    }
                )
        _record_task(conn, doc_id, "解析", "成功", f"生成 {len(elements)} 个页面元素")
        _record_task(conn, doc_id, "描述", "成功", "表格与正文元素已整理")
        chunk_ids = replace_document_chunks(conn, doc_id, kb_id, elements)
        _record_task(conn, doc_id, "切分", "成功", f"生成 {len(chunk_ids)} 个知识片段")
        _record_task(conn, doc_id, "向量化", "成功", "已写入 192 维混合检索向量")
        conn.execute("UPDATE documents SET process_stage = '待抽取', progress = 76, updated_at = ? WHERE id = ?", (now, doc_id))
        if process_graph:
            total_relations = 0
            for chunk_id in chunk_ids:
                row = conn.execute("SELECT title, content FROM knowledge_chunks WHERE id = ?", (chunk_id,)).fetchone()
                _, relation_count = extract_graph_from_text(
                    conn, kb_id, doc_id, chunk_id, row["title"] + "\n" + row["content"]
                )
                total_relations += relation_count
            _record_task(conn, doc_id, "抽取", "成功", f"新增 {total_relations} 条候选关系")
        conn.execute(
            "UPDATE documents SET process_stage = '已完成', progress = 100, updated_at = ? WHERE id = ?",
            (utcnow(), doc_id),
        )
    return doc_id
