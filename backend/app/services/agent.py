from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from ..database import get_conn, json_load, json_dump, utcnow


def _find_connector(prompt: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        rows = [dict(row) for row in conn.execute("SELECT * FROM connectors WHERE status != 'disconnected' ORDER BY id").fetchall()]
    text = prompt.lower()
    aliases = {
        "mysql": ["mysql", "订单主库", "订单"],
        "api": ["api", "抖音", "接口"],
        "feishu": ["飞书", "多维表格", "审批"],
        "wecom": ["企微", "企业微信", "客户"],
        "oss": ["oss", "对象存储", "文件"],
        "kafka": ["kafka", "埋点", "行为", "流"],
        "postgres": ["postgres", "pg", "数仓"],
        "sap": ["sap", "erp"],
        "payment": ["支付", "账单", "财务", "退款"],
    }
    for row in rows:
        haystack = f"{row['name']} {row['type']} {row['category']}".lower()
        for key, words in aliases.items():
            if key in haystack and any(word in text for word in words):
                return row
        for token in re.findall(r"[a-zA-Z0-9\u4e00-\u9fff]{2,}", row["name"]):
            if token.lower() in text:
                return row
    return rows[0] if rows else None


def _step(step_id: str, kind: str, name: str, subtitle: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"id": step_id, "type": kind, "name": name, "subtitle": subtitle, "config": config or {}}


def local_plan(prompt: str) -> dict[str, Any]:
    text = prompt.lower()
    connector = _find_connector(prompt)
    connector_id = connector["id"] if connector else 1
    connector_name = connector["name"] if connector else "MySQL · 订单主库"

    if any(word in text for word in ("客户", "会员", "360", "画像", "标签")):
        name = "客户 360 标签融合"
        description = "融合客户主数据、交易与活跃行为，生成可复用的客户标签宽表。"
        target = "dws_customer_360"
        steps = [
            _step("source", "source", f"读取 · {connector_name}", "增量抽取客户与交易字段", {"object": "customers"}),
            _step("agent-map", "agent_map", "Agent 语义映射", "统一字段命名与口径", {"mapping": {"customer_id": "customer_id", "customer_name": "customer_name", "level": "member_level", "total_spend": "lifetime_value"}}),
            _step("dedupe", "dedupe", "身份归一", "按 customer_id 去重", {"keys": ["customer_id"]}),
            _step("derive", "derive", "衍生价值分层", "按累计消费生成客户价值分桶", {"field": "value_tier", "operation": "bucket", "source": "lifetime_value", "cuts": [500, 2000, 8000], "labels": ["潜力客", "成长客", "高价值", "黑金客"]}),
            _step("quality", "quality", "质量门", "主键唯一、姓名非空、消费金额合理", {}),
            _step("sink", "sink", "写入 · 客户 360 宽表", target, {"target": target}),
        ]
        rules = [
            {"field": "customer_id", "rule": "not_null", "level": "error"},
            {"field": "customer_id", "rule": "unique", "level": "error"},
            {"field": "customer_name", "rule": "not_null", "level": "warn"},
            {"field": "lifetime_value", "rule": "min", "value": 0, "level": "warn"},
        ]
        schedule = "0 3 * * *"
        explanation = ["识别到客户 360 分析意图，优先复用客户主数据连接。", "增加身份归一与价值分桶，结果可直接进入 CRM 与经营分析。", "质量门将拦截重复主键，并对空值与负金额发出告警。"]
    elif any(word in text for word in ("日报", "报表", "经营", "汇总", "销售额", "gmv", "统计")):
        name = "每日经营指标汇总"
        description = "按渠道与日期聚合订单金额，产出每日经营分析底表。"
        target = "ads_daily_business"
        steps = [
            _step("source", "source", f"读取 · {connector_name}", "抽取当日增量订单", {"object": "orders"}),
            _step("filter", "filter", "过滤无效订单", "仅保留已支付与已完成订单", {"field": "status", "op": "in", "value": ["已支付", "已完成", "已发货"]}),
            _step("agent-map", "agent_map", "Agent 字段对齐", "统一金额与渠道口径", {"mapping": {"channel": "channel_name", "amount": "order_amount"}}),
            _step("aggregate", "aggregate", "聚合经营指标", "按渠道计算订单数与销售额", {"group_by": ["channel_name"], "metric": "order_amount", "op": "sum", "as": "gmv"}),
            _step("quality", "quality", "质量门", "金额不得为负，渠道不得为空", {}),
            _step("sink", "sink", "写入 · 经营指标表", target, {"target": target}),
        ]
        rules = [
            {"field": "channel_name", "rule": "not_null", "level": "error"},
            {"field": "gmv", "rule": "min", "value": 0, "level": "error"},
        ]
        schedule = "0 8 * * *"
        explanation = ["识别到经营日报需求，自动选择订单主库作为数据源。", "已内置无效订单过滤与渠道聚合，输出字段可直接用于 BI。", "为渠道空值和负 GMV 配置硬拦截。"]
    elif any(word in text for word in ("实时", "流", "kafka", "埋点", "行为")):
        name = "行为事件实时清洗"
        description = "消费行为事件流，完成字段标准化、去重与 PII 脱敏后写入数据湖。"
        target = "dwd_user_event_stream"
        steps = [
            _step("source", "source", f"读取 · {connector_name}", "消费实时事件主题", {"topic": "user_events"}),
            _step("agent-map", "agent_map", "Agent 语义识别", "识别事件时间、设备与用户主键", {"mapping": {"event_time": "event_at", "user_id": "member_id"}}),
            _step("dedupe", "dedupe", "事件幂等去重", "按 event_id 保证 exactly-once 语义", {"keys": ["event_id"]}),
            _step("cast", "cast", "时长类型修正", "将 duration_sec 转为数值", {"field": "duration_sec", "to": "integer"}),
            _step("quality", "quality", "质量门", "主键非空且唯一、事件类型合法", {}),
            _step("sink", "sink", "写入 · 实时明细层", target, {"target": target}),
        ]
        rules = [
            {"field": "event_id", "rule": "not_null", "level": "error"},
            {"field": "event_id", "rule": "unique", "level": "error"},
            {"field": "duration_sec", "rule": "min", "value": 0, "level": "warn"},
        ]
        schedule = "*/5 * * * *"
        explanation = ["识别到实时行为流场景，优先接入 Kafka 连接器。", "加入事件幂等去重，避免重放造成重复统计。", "运行频率设为每 5 分钟微批，兼顾实时性与成本。"]
    else:
        name = "订单履约标准同步"
        description = "从业务库增量抽取订单，完成清洗、去重与金额校验后写入分析数仓。"
        target = "dwd_order_fulfillment"
        steps = [
            _step("source", "source", f"读取 · {connector_name}", "增量抽取订单数据", {"object": "orders"}),
            _step("agent-map", "agent_map", "Agent 语义映射", "识别 10 个核心字段并统一命名", {"mapping": {"order_id": "order_id", "customer_name": "customer_name", "amount": "order_amount", "channel": "channel_name"}}),
            _step("filter", "filter", "过滤测试与退款单", "排除退款及待付款订单", {"field": "status", "op": "in", "value": ["已支付", "已发货", "已完成"]}),
            _step("cast", "cast", "金额精度修正", "统一金额为两位小数", {"field": "order_amount", "to": "decimal"}),
            _step("derive", "derive", "生成客户价值分桶", "按订单金额划分客单层级", {"field": "order_tier", "operation": "bucket", "source": "order_amount", "cuts": [100, 500, 1000], "labels": ["低客单", "中客单", "高客单", "超高客单"]}),
            _step("dedupe", "dedupe", "订单主键去重", "按 order_id 保证幂等", {"keys": ["order_id"]}),
            _step("quality", "quality", "质量门", "订单号唯一、金额非负、渠道非空", {}),
            _step("sink", "sink", "写入 · 订单明细层", target, {"target": target}),
        ]
        rules = [
            {"field": "order_id", "rule": "not_null", "level": "error"},
            {"field": "order_id", "rule": "unique", "level": "error"},
            {"field": "order_amount", "rule": "min", "value": 0, "level": "error"},
            {"field": "channel_name", "rule": "not_null", "level": "warn"},
        ]
        schedule = "*/15 * * * *"
        explanation = ["识别到订单同步意图，自动选择最匹配的业务库连接。", "已生成 8 个节点：读取、语义映射、过滤、类型修正、衍生字段、去重、质量门与写入。", "主键与金额采用硬拦截，渠道空值采用告警，避免脏数据扩散。"]

    return {
        "name": name,
        "description": description,
        "source_connector_id": connector_id,
        "source_connector_name": connector_name,
        "target_name": target,
        "schedule": schedule,
        "mode": "stream" if "*/5" in schedule else "agent",
        "tags": ["Agent 生成", "已校验"],
        "steps": steps,
        "quality_rules": rules,
        "explanation": explanation,
        "confidence": 0.94,
        "estimated_build_seconds": 26,
    }


def _known_columns(connector_id: int | None) -> set[str]:
    try:
        from .engine import _source_rows
        with get_conn() as conn:
            row = conn.execute("SELECT * FROM connectors WHERE id=?", (connector_id,)).fetchone()
        if not row:
            return set()
        rows = _source_rows(dict(row))
        return set(rows[0].keys()) if rows else set()
    except Exception:
        return set()


def _plan_is_safe(plan: dict[str, Any], source_columns: set[str]) -> bool:
    if not source_columns:
        return True
    known = set(source_columns)
    steps = plan.get("steps")
    if not isinstance(steps, list) or len(steps) < 3:
        return False
    for step in steps:
        if not isinstance(step, dict):
            return False
        kind = step.get("type")
        config = step.get("config") if isinstance(step.get("config"), dict) else {}
        if kind in ("agent_map", "rename"):
            for old, new in (config.get("mapping") or {}).items():
                if old not in known:
                    return False
                known.add(new)
        elif kind in ("select",):
            for field in config.get("fields") or []:
                if field not in known:
                    return False
        elif kind == "filter":
            rules = config.get("filters") if isinstance(config.get("filters"), list) else [config]
            if any(rule.get("field") not in known for rule in rules if rule.get("field")):
                return False
        elif kind == "cast":
            specs = config.get("fields") if isinstance(config.get("fields"), list) else [config]
            if any((spec.get("field") not in known) for spec in specs if spec.get("field")):
                return False
        elif kind == "dedupe":
            if any(key not in known for key in (config.get("keys") or [])):
                return False
        elif kind == "derive":
            specs = config.get("fields") if isinstance(config.get("fields"), list) else [config]
            for spec in specs:
                field = spec.get("field") or spec.get("name")
                if not field:
                    return False
                expr = str(spec.get("expr") or "")
                if "(" in expr and ")" in expr:
                    arg = expr[expr.index("(") + 1:expr.index(")")].strip()
                    if arg and arg not in known:
                        return False
                source = spec.get("source")
                if isinstance(source, list):
                    if any(item not in known for item in source):
                        return False
                elif source and source not in known:
                    return False
                known.add(field)
        elif kind == "aggregate":
            if any(field not in known for field in (config.get("group_by") or [])):
                return False
            metrics = config.get("metrics") if isinstance(config.get("metrics"), list) else [config]
            for metric in metrics:
                field = metric.get("field") or metric.get("metric")
                if metric.get("op") != "count" and field not in known:
                    return False
                alias = metric.get("as")
                if alias:
                    known.add(alias)
        elif kind == "sort":
            specs = config.get("fields") if isinstance(config.get("fields"), list) else []
            fields = [spec.get("field") for spec in specs if isinstance(spec, dict)]
            if not fields:
                fields = config.get("by") if isinstance(config.get("by"), list) else ([config.get("field")] if config.get("field") else [])
            if any(field and field not in known for field in fields):
                return False
        elif kind == "limit":
            continue
        elif kind == "quality":
            for rule in config.get("rules") or []:
                if rule.get("field") and rule["field"] not in known:
                    return False
    for rule in plan.get("quality_rules") or []:
        if isinstance(rule, dict) and rule.get("field") and rule["field"] not in known:
            return False
    return True


def _llm_plan(prompt: str, fallback: dict[str, Any]) -> dict[str, Any] | None:
    api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("TUNAN_LLM_API_KEY")
    if not api_key:
        return None
    base_url = (os.getenv("TUNAN_LLM_BASE_URL") or "https://api.deepseek.com").rstrip("/")
    model = os.getenv("TUNAN_LLM_MODEL") or "deepseek-chat"
    source_columns = _known_columns(fallback.get("source_connector_id"))
    system = (
        "你是兔南 ETL-Agent 的流水线架构师。只输出 JSON，不要 Markdown。"
        "只能使用用户给出的 source_columns 字段，绝不能编造字段名。转换步骤新增的字段可以用于后续步骤。"
        "JSON 必须包含 name, description, target_name, schedule, mode, tags, steps, quality_rules, explanation, confidence。"
        "steps 每项包含 id,type,name,subtitle,config；type 只能使用 source, agent_map, filter, dedupe, cast, derive, aggregate, sort, limit, quality, sink。"
        "filter 的 config 使用 field/op/value；cast 使用 field/to；derive 使用 field 和 expr；aggregate 使用 group_by 与 metrics 数组；sort 使用 fields 数组。"
    )
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": (
                        f"用户需求：{prompt}\n"
                        f"source_columns：{json.dumps(sorted(source_columns), ensure_ascii=False)}\n"
                        f"可参考的基础方案：{json.dumps(fallback, ensure_ascii=False)}"
                    )},
                ],
            },
            timeout=25,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"].strip()
        content = re.sub(r"^```(?:json)?|```$", "", content, flags=re.MULTILINE).strip()
        data = json.loads(content)
        if not isinstance(data, dict) or not _plan_is_safe(data, source_columns):
            return None
        merged = dict(fallback)
        merged.update(data)
        merged["source_connector_id"] = fallback["source_connector_id"]
        merged["source_connector_name"] = fallback["source_connector_name"]
        merged["generated_by"] = model
        return merged
    except Exception:
        return None


def generate_plan(prompt: str, user_id: int | None = None) -> dict[str, Any]:
    prompt = prompt.strip()
    fallback = local_plan(prompt)
    plan = _llm_plan(prompt, fallback) or fallback
    plan.setdefault("generated_by", "tunan-local-agent")

    now = utcnow()
    with get_conn() as conn:
        session = conn.execute(
            "SELECT id FROM agent_sessions WHERE user_id IS ? ORDER BY updated_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        if session:
            session_id = int(session["id"])
            conn.execute("UPDATE agent_sessions SET title=?, updated_at=? WHERE id=?", (prompt[:40], now, session_id))
        else:
            cur = conn.execute("INSERT INTO agent_sessions (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)", (user_id, prompt[:40], now, now))
            session_id = int(cur.lastrowid)
        conn.execute("INSERT INTO agent_messages (session_id, role, content, created_at) VALUES (?, 'user', ?, ?)", (session_id, prompt, now))
        reply = "我把需求拆成了一条可执行流水线，并对主键、金额与空值配置了质量门。你可以先在工作室预览，再一键保存运行。"
        conn.execute(
            "INSERT INTO agent_messages (session_id, role, content, plan_json, created_at) VALUES (?, 'assistant', ?, ?, ?)",
            (session_id, reply, json_dump(plan), utcnow()),
        )
    plan["session_id"] = session_id
    plan["reply"] = "我把需求拆成了一条可执行流水线，并对主键、金额与空值配置了质量门。你可以先在工作室预览，再一键保存运行。"
    return plan


def list_agent_history(user_id: int | None = None, limit: int = 12) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM agent_sessions WHERE user_id IS ? ORDER BY updated_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            messages = conn.execute("SELECT * FROM agent_messages WHERE session_id=? ORDER BY id DESC LIMIT 6", (item["id"],)).fetchall()
            item["messages"] = [
                {**dict(message), "plan": json_load(message["plan_json"], {})}
                for message in reversed(messages)
            ]
            for message in item["messages"]:
                message.pop("plan_json", None)
            result.append(item)
    return result
