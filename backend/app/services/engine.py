from __future__ import annotations

import hashlib
import json
import random
import re
import time
from datetime import datetime, timezone
from typing import Any

from ..database import get_conn, json_dump, json_load, utcnow


def _source_rows(connector: dict) -> list[dict[str, Any]]:
    config = connector.get("config") or json_load(connector.get("config_json"), {}) or {}
    stored = config.get("rows")
    if isinstance(stored, list) and stored:
        return [row for row in stored if isinstance(row, dict)]

    seed = int(hashlib.sha1(f"{connector.get('id')}:{connector.get('name')}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    name = f"{connector.get('name', '')} {connector.get('type', '')}".lower()
    cities = ["上海", "杭州", "深圳", "成都", "北京", "武汉", "南京", "厦门"]
    channels = ["小程序", "抖音", "天猫", "线下门店", "企业微信"]
    surnames = ["陈", "林", "周", "许", "沈", "顾", "陆", "苏", "江", "叶"]
    names = ["知夏", "一诺", "嘉禾", "清和", "星野", "可心", "言川", "安然"]

    if any(word in name for word in ("客户", "crm", "企微", "会员")):
        return [
            {
                "customer_id": f"C{10001 + i}",
                "customer_name": rng.choice(surnames) + rng.choice(names),
                "phone": f"138{rng.randint(10000000, 99999999)}",
                "level": rng.choice(["金卡", "银卡", "普通", "黑金"]),
                "city": rng.choice(cities),
                "channel": rng.choice(channels),
                "total_spend": round(rng.uniform(280, 16800), 2),
                "last_active": f"2026-12-{rng.randint(1, 18):02d}",
                "tags": rng.choice(["高复购,母婴", "新客,美妆", "高客单,数码", "沉睡,待召回"]),
            }
            for i in range(48)
        ]

    if any(word in name for word in ("支付", "账单", "财务", "退款")):
        return [
            {
                "payment_id": f"P202612{180000 + i}",
                "order_id": f"TN{2026121800 + i}",
                "amount": round(rng.uniform(69, 3200), 2),
                "method": rng.choice(["微信支付", "支付宝", "银联", "余额"]),
                "status": rng.choice(["已支付", "已支付", "已支付", "已退款", "待确认"]),
                "paid_at": f"2026-12-{rng.randint(1, 18):02d} {rng.randint(8, 22):02d}:{rng.randint(0, 59):02d}",
                "merchant": rng.choice(["兔南旗舰店", "兔南生活馆", "兔南企业购"]),
            }
            for i in range(42)
        ]

    if any(word in name for word in ("kafka", "行为", "埋点", "日志", "stream")):
        return [
            {
                "event_id": f"E{900000 + i}",
                "user_id": f"U{rng.randint(2000, 9000)}",
                "event_type": rng.choice(["view_item", "add_cart", "purchase", "search", "share"]),
                "page": rng.choice(["/home", "/goods/1024", "/cart", "/checkout", "/search"]),
                "device": rng.choice(["iOS", "Android", "Web", "MiniProgram"]),
                "duration_sec": rng.randint(2, 360),
                "event_time": f"2026-12-18T1{rng.randint(0, 7)}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}Z",
            }
            for i in range(64)
        ]

    if any(word in name for word in ("飞书", "审批", "多维", "oa")):
        return [
            {
                "record_id": f"RC{5000 + i}",
                "process_name": rng.choice(["采购申请", "费用报销", "供应商准入", "合同审批"]),
                "applicant": rng.choice(surnames) + rng.choice(names),
                "department": rng.choice(["供应链", "市场部", "产品部", "财务部", "运营部"]),
                "amount": round(rng.uniform(200, 58000), 2),
                "approval_status": rng.choice(["已通过", "已通过", "审批中", "已驳回"]),
                "submitted_at": f"2026-12-{rng.randint(1, 18):02d}",
            }
            for i in range(36)
        ]

    # Default: orders
    return [
        {
            "order_id": f"TN202612{1800 + i:04d}",
            "customer_name": rng.choice(surnames) + rng.choice(names),
            "channel": rng.choice(channels),
            "city": rng.choice(cities),
            "amount": round(rng.uniform(49, 2899), 2),
            "status": rng.choice(["已支付", "已支付", "已发货", "已完成", "已退款", "待付款"]),
            "sku_count": rng.randint(1, 6),
            "coupon_amount": rng.choice([0, 0, 10, 20, 50]),
            "paid_at": f"2026-12-{rng.randint(1, 18):02d} {rng.randint(8, 22):02d}:{rng.randint(0, 59):02d}",
            "source_updated_at": f"2026-12-18 {rng.randint(0, 15):02d}:{rng.randint(0, 59):02d}",
        }
        for i in range(56)
    ]


def infer_columns(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not rows:
        return []
    names: list[str] = []
    for row in rows[:100]:
        for key in row.keys():
            if key not in names:
                names.append(key)
    columns = []
    for name in names:
        value = next((row.get(name) for row in rows if row.get(name) is not None), None)
        if isinstance(value, bool):
            kind = "boolean"
        elif isinstance(value, int):
            kind = "integer"
        elif isinstance(value, float):
            kind = "decimal"
        elif isinstance(value, (dict, list)):
            kind = "json"
        else:
            kind = "string"
        non_empty = sum(1 for row in rows if row.get(name) not in (None, ""))
        columns.append({"name": name, "type": kind, "nullable": non_empty < len(rows), "coverage": round(non_empty / max(len(rows), 1) * 100, 1)})
    return columns


def _clean_value(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value


def _apply_filter(row: dict[str, Any], config: dict[str, Any]) -> bool:
    field = config.get("field")
    op = config.get("op", "eq")
    expected = config.get("value")
    actual = row.get(field)
    if actual is None:
        return False
    try:
        if op == "eq":
            return str(actual).lower() == str(expected).lower()
        if op == "ne":
            return str(actual).lower() != str(expected).lower()
        if op == "gt":
            return float(actual) > float(expected)
        if op == "gte":
            return float(actual) >= float(expected)
        if op == "lt":
            return float(actual) < float(expected)
        if op == "lte":
            return float(actual) <= float(expected)
        if op == "contains":
            return str(expected).lower() in str(actual).lower()
        if op == "not_contains":
            return str(expected).lower() not in str(actual).lower()
        if op == "in":
            values = expected if isinstance(expected, list) else str(expected).split(",")
            return str(actual) in {str(item.strip()) for item in values}
        if op == "not_null":
            return actual not in (None, "")
    except Exception:
        return False
    return True


def _aggregate_value(items: list[dict[str, Any]], metric: str | None, operation: str) -> Any:
    if operation == "count":
        return len(items)
    values: list[float] = []
    for item in items:
        try:
            values.append(float(item.get(metric) or 0))
        except Exception:
            pass
    if operation == "avg":
        return round(sum(values) / max(len(values), 1), 2)
    if operation == "max":
        return max(values) if values else 0
    if operation == "min":
        return min(values) if values else 0
    return round(sum(values), 2)


def _apply_transform(rows: list[dict[str, Any]], step: dict[str, Any]) -> list[dict[str, Any]]:
    kind = step.get("type", "transform")
    config = step.get("config") or {}
    if not rows:
        return rows

    if kind in ("select", "agent_map"):
        fields = config.get("fields") or []
        mapping = config.get("mapping") or {}
        if not fields and not mapping:
            return rows
        output = []
        for row in rows:
            item = {field: row.get(field) for field in fields if field in row} if fields else dict(row)
            for old, new in mapping.items():
                if old in item:
                    item[new] = item.pop(old)
            output.append(item)
        return output

    if kind == "rename":
        mapping = config.get("mapping") or {}
        output = []
        for row in rows:
            item = dict(row)
            for old, new in mapping.items():
                if old in item:
                    item[new] = item.pop(old)
            output.append(item)
        return output

    if kind == "filter":
        filters = config.get("filters") if isinstance(config.get("filters"), list) else [config]
        output = []
        for row in rows:
            ok = True
            for rule in filters:
                if not _apply_filter(row, rule):
                    ok = False
                    break
            if ok:
                output.append(row)
        return output

    if kind == "dedupe":
        keys = config.get("keys") or []
        seen: set[tuple[Any, ...]] = set()
        output = []
        for row in rows:
            key = tuple(row.get(item) for item in keys) if keys else tuple(sorted((k, str(v)) for k, v in row.items()))
            if key not in seen:
                seen.add(key)
                output.append(row)
        return output

    if kind == "cast":
        specs = config.get("fields") if isinstance(config.get("fields"), list) else [config]
        output = [dict(row) for row in rows]
        for spec in specs:
            field = spec.get("field")
            target = spec.get("to") or spec.get("type") or "string"
            if not field:
                continue
            for item in output:
                value = item.get(field)
                try:
                    if target in ("integer", "int"):
                        item[field] = int(float(value)) if value not in (None, "") else None
                    elif target in ("decimal", "float", "number"):
                        item[field] = round(float(value), 2) if value not in (None, "") else None
                    elif target in ("boolean", "bool"):
                        item[field] = str(value).lower() in ("1", "true", "yes", "是")
                    elif target == "date":
                        text = str(value or "").strip()
                        item[field] = text[:10] if text else None
                    else:
                        item[field] = "" if value is None else str(value)
                except Exception:
                    item[field] = None
        return [{key: _clean_value(val) for key, val in item.items()} for item in output]

    if kind == "mask":
        field = config.get("field")
        keep = int(config.get("keep", 3))
        output = []
        for row in rows:
            item = dict(row)
            value = str(item.get(field) or "")
            if len(value) > keep:
                item[field] = value[:keep] + "*" * max(4, len(value) - keep)
            output.append(item)
        return output

    if kind == "derive":
        specs = config.get("fields") if isinstance(config.get("fields"), list) else [config]
        output = [dict(row) for row in rows]
        for spec in specs:
            field = spec.get("field") or spec.get("name") or "new_field"
            source = spec.get("source") or ""
            operation = spec.get("operation") or "expr"
            expression = str(spec.get("expr") or "").strip()
            for item in output:
                if operation == "bucket" or source:
                    if spec.get("cuts"):
                        value = float(item.get(source) or 0)
                        cuts = spec.get("cuts") or [100, 500, 1000]
                        labels = spec.get("labels") or ["低客单", "中客单", "高客单", "超高客单"]
                        index = sum(value >= cut for cut in cuts)
                        item[field] = labels[min(index, len(labels) - 1)]
                    elif spec.get("operation") == "concat":
                        sources = source if isinstance(source, list) else [source]
                        item[field] = spec.get("separator", "-").join(str(item.get(key, "")) for key in sources if key)
                elif expression:
                    match = re.match(r"(\w+)\(([^)]+)\)", expression)
                    if match:
                        fn, arg = match.group(1).lower(), match.group(2).strip()
                        raw = str(item.get(arg) or "")
                        if fn == "date":
                            item[field] = raw[:10]
                        elif fn == "lower":
                            item[field] = raw.lower()
                        elif fn == "upper":
                            item[field] = raw.upper()
                        elif fn == "trim":
                            item[field] = raw.strip()
                        else:
                            item[field] = raw
        return output

    if kind == "aggregate":
        group_by = config.get("group_by") or []
        metrics = config.get("metrics") if isinstance(config.get("metrics"), list) else [{
            "field": config.get("metric"), "op": config.get("op", "sum"), "as": config.get("as") or f"{config.get('op', 'sum')}_{config.get('metric')}",
        }]
        buckets: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
        for row in rows:
            key = tuple(row.get(field) for field in group_by)
            buckets.setdefault(key, []).append(row)
        output = []
        for key, items in buckets.items():
            record = {field: value for field, value in zip(group_by, key)}
            for metric in metrics:
                metric_field = metric.get("field") or metric.get("metric")
                operation = metric.get("op", "sum")
                alias = metric.get("as") or f"{operation}_{metric_field}"
                record[alias] = _aggregate_value(items, metric_field, operation)
            output.append(record)
        return output

    if kind == "sort":
        specs = config.get("fields") if isinstance(config.get("fields"), list) else [{"field": config.get("field"), "order": config.get("direction", "desc")}]
        output = list(rows)
        for spec in reversed(specs):
            field = spec.get("field")
            if not field:
                continue
            descending = (spec.get("order") or spec.get("direction") or "asc").lower() in ("desc", "descending")
            output.sort(key=lambda row: (row.get(field) is None, row.get(field) if isinstance(row.get(field), (int, float)) else str(row.get(field) or "")), reverse=descending)
        return output

    if kind == "limit":
        return rows[: int(config.get("count", 100))]

    return rows


def _apply_quality(rows: list[dict[str, Any]], rules: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], float, int, list[str]]:
    if not rules:
        return rows, 100.0, 0, []
    kept: list[dict[str, Any]] = []
    rejected = 0
    issues: list[str] = []
    passed = 0
    total = 0
    for row in rows:
        row_ok = True
        for rule in rules:
            field = rule.get("field")
            kind = rule.get("rule", "not_null")
            value = row.get(field)
            total += 1
            ok = True
            if kind == "not_null":
                ok = value not in (None, "")
            elif kind == "unique":
                # uniqueness is checked below across the batch
                ok = True
            elif kind == "min":
                ok = value is not None and float(value) >= float(rule.get("value", 0))
            elif kind == "max":
                ok = value is not None and float(value) <= float(rule.get("value", 0))
            elif kind == "regex":
                ok = bool(re.match(str(rule.get("value", ".*")), str(value or "")))
            if ok:
                passed += 1
            else:
                row_ok = False
                issues.append(f"{field} 未通过 {kind}")
        if row_ok:
            kept.append(row)
        else:
            rejected += 1

    unique_checks = [rule for rule in rules if rule.get("rule") == "unique"]
    for rule in unique_checks:
        field = rule.get("field")
        seen: set[str] = set()
        unique_rows = []
        for row in kept:
            value = str(row.get(field))
            total += 1
            if value in seen:
                rejected += 1
                row_ok = False
                issues.append(f"{field} 存在重复值")
            else:
                seen.add(value)
                unique_rows.append(row)
                passed += 1
        kept = unique_rows

    score = round(passed / max(total, 1) * 100, 1) if total else 100.0
    return kept, score, rejected, list(dict.fromkeys(issues))[:8]


def _slug(value: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "_", value).strip("_").lower()
    return text[:60] or "dataset"


def execute_pipeline(pipeline: dict[str, Any], connector: dict[str, Any] | None, trigger: str = "manual", user_id: int | None = None) -> dict[str, Any]:
    started = time.perf_counter()
    started_at = utcnow()
    steps = pipeline.get("steps") or json_load(pipeline.get("steps_json"), []) or []
    quality_rules = pipeline.get("quality_rules") or json_load(pipeline.get("quality_rules_json"), []) or []
    logs: list[dict[str, Any]] = []
    rows_read = 0
    rows_rejected = 0
    quality_score = 100.0
    rows: list[dict[str, Any]] = []

    with get_conn() as conn:
        cursor = conn.execute(
            "INSERT INTO pipeline_runs (pipeline_id, trigger, status, started_at, created_by) VALUES (?, ?, 'running', ?, ?)",
            (pipeline["id"], trigger, started_at, user_id),
        )
        run_id = int(cursor.lastrowid)
        conn.commit()

    try:
        for step in steps:
            step_started = time.perf_counter()
            kind = step.get("type", "transform")
            if kind == "source":
                rows = _source_rows(connector or {"id": 0, "name": "演示数据", "type": "seed"})
                rows_read = len(rows)
                detail = f"读取 {rows_read} 行，字段 {len(rows[0]) if rows else 0} 个"
            elif kind == "quality":
                rows, quality_score, rejected, issues = _apply_quality(rows, step.get("rules") or quality_rules)
                rows_rejected += rejected
                detail = f"质量得分 {quality_score}，拦截 {rejected} 行" + (f"；{', '.join(issues[:2])}" if issues else "")
            elif kind == "sink":
                detail = f"写入 {step.get('config', {}).get('target', pipeline.get('target_name', '数据湖'))}"
            else:
                before = len(rows)
                rows = _apply_transform(rows, step)
                if kind in ("filter", "dedupe", "limit"):
                    rows_rejected += max(before - len(rows), 0)
                detail = f"输入 {before} 行，输出 {len(rows)} 行"
            elapsed = int((time.perf_counter() - step_started) * 1000) + 1
            logs.append({
                "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "step_id": step.get("id"),
                "step": step.get("name", "处理步骤"),
                "level": "success",
                "message": detail,
                "duration_ms": elapsed,
            })

        if not any(step.get("type") == "quality" for step in steps) and quality_rules:
            rows, quality_score, rejected, _ = _apply_quality(rows, quality_rules)
            rows_rejected += rejected

        # If no sink declared, still materialize the output for observability.
        duration_ms = max(int((time.perf_counter() - started) * 1000), 1)
        finished_at = utcnow()
        columns = infer_columns(rows)
        sample = rows[:8]
        target_name = pipeline.get("target_name") or "tunan_clean"
        table_name = f"mart_{pipeline['id']}_{_slug(target_name)}"
        lineage = {
            "sources": [connector.get("name") if connector else "演示数据源"],
            "pipeline": pipeline.get("name"),
            "steps": [{"type": step.get("type"), "name": step.get("name")} for step in steps],
            "target": target_name,
        }
        bytes_processed = len(json.dumps(rows, ensure_ascii=False).encode("utf-8"))

        with get_conn() as conn:
            dataset = conn.execute("SELECT id FROM datasets WHERE pipeline_id = ? OR table_name = ? ORDER BY id LIMIT 1", (pipeline["id"], table_name)).fetchone()
            if dataset:
                dataset_id = int(dataset["id"])
                conn.execute(
                    """UPDATE datasets SET name=?, table_name=?, description=?, source_connector_id=?, pipeline_id=?, rows_count=?,
                    columns_json=?, sample_json=?, quality_score=?, freshness_at=?, lineage_json=?, updated_at=? WHERE id=?""",
                    (
                        pipeline["name"], table_name, pipeline.get("description", ""), pipeline.get("source_connector_id"), pipeline["id"],
                        len(rows), json_dump(columns), json_dump(sample), quality_score, finished_at, json_dump(lineage), finished_at, dataset_id,
                    ),
                )
                conn.execute("DELETE FROM dataset_rows WHERE dataset_id = ?", (dataset_id,))
            else:
                cur = conn.execute(
                    """INSERT INTO datasets (name, table_name, description, domain, owner_id, source_connector_id, pipeline_id, rows_count,
                    columns_json, sample_json, quality_score, freshness_at, lineage_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        pipeline["name"], table_name, pipeline.get("description", ""), "生产数据", user_id, pipeline.get("source_connector_id"),
                        pipeline["id"], len(rows), json_dump(columns), json_dump(sample), quality_score, finished_at, json_dump(lineage), finished_at, finished_at,
                    ),
                )
                dataset_id = int(cur.lastrowid)
            now = utcnow()
            if rows:
                conn.executemany(
                    "INSERT INTO dataset_rows (dataset_id, row_json, created_at) VALUES (?, ?, ?)",
                    [(dataset_id, json_dump(row), now) for row in rows],
                )
            conn.execute(
                """UPDATE pipeline_runs SET status='success', finished_at=?, duration_ms=?, rows_read=?, rows_written=?, rows_rejected=?,
                bytes_processed=?, quality_score=?, logs_json=? WHERE id=?""",
                (finished_at, duration_ms, rows_read, len(rows), rows_rejected, bytes_processed, quality_score, json_dump(logs), run_id),
            )
            previous = conn.execute("SELECT success_rate, avg_duration_ms FROM pipelines WHERE id=?", (pipeline["id"],)).fetchone()
            old_rate = float(previous["success_rate"]) if previous else 100.0
            old_avg = int(previous["avg_duration_ms"]) if previous else 0
            conn.execute(
                "UPDATE pipelines SET last_run_at=?, last_run_status='success', success_rate=?, avg_duration_ms=?, updated_at=? WHERE id=?",
                (finished_at, round(old_rate * 0.8 + 20, 1), int(old_avg * 0.7 + duration_ms * 0.3), now, pipeline["id"]),
            )
            conn.execute(
                "INSERT INTO audit_logs (user_id, action, resource_type, resource_id, detail, created_at) VALUES (?, 'pipeline.run', 'pipeline', ?, ?, ?)",
                (user_id, pipeline["id"], f"手动运行成功，输出 {len(rows)} 行", now),
            )
        return get_run(run_id)  # type: ignore[name-defined]
    except Exception as exc:
        duration_ms = max(int((time.perf_counter() - started) * 1000), 1)
        finished_at = utcnow()
        logs.append({"time": finished_at, "level": "error", "step": "运行失败", "message": str(exc), "duration_ms": duration_ms})
        with get_conn() as conn:
            conn.execute(
                "UPDATE pipeline_runs SET status='failed', finished_at=?, duration_ms=?, logs_json=?, error_message=? WHERE id=?",
                (finished_at, duration_ms, json_dump(logs), str(exc), run_id),
            )
            conn.execute("UPDATE pipelines SET last_run_at=?, last_run_status='failed', updated_at=? WHERE id=?", (finished_at, finished_at, pipeline["id"]))
        return get_run(run_id)  # type: ignore[name-defined]


def _serialize_run(row: dict[str, Any]) -> dict[str, Any]:
    item = dict(row)
    item["logs"] = json_load(item.pop("logs_json", "[]"), [])
    return item


def get_run(run_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """SELECT r.*, p.name AS pipeline_name, p.mode AS pipeline_mode
            FROM pipeline_runs r JOIN pipelines p ON p.id = r.pipeline_id WHERE r.id = ?""",
            (run_id,),
        ).fetchone()
    return _serialize_run(dict(row)) if row else None


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT r.*, p.name AS pipeline_name, p.mode AS pipeline_mode
            FROM pipeline_runs r JOIN pipelines p ON p.id = r.pipeline_id ORDER BY r.started_at DESC, r.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [_serialize_run(dict(row)) for row in rows]


def should_run_schedule(schedule: str, last_run_at: str | None, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    if not schedule or schedule == "手动触发":
        return False
    if last_run_at:
        try:
            last = datetime.fromisoformat(last_run_at)
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            if (now - last).total_seconds() < 45:
                return False
        except Exception:
            pass
    minute_match = re.match(r"^\*/(\d+)\s+\*\s+\*\s+\*\s+\*$", schedule.strip())
    if minute_match:
        step = max(int(minute_match.group(1)), 1)
        return now.minute % step == 0
    daily_match = re.match(r"^(\d+)\s+(\d+)\s+\*\s+\*\s+\*$", schedule.strip())
    if daily_match:
        minute, hour = int(daily_match.group(1)), int(daily_match.group(2))
        return now.minute == minute and now.hour == hour and (not last_run_at or not str(last_run_at).startswith(now.strftime("%Y-%m-%d")))
    return False


def run_due_pipelines() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc)
    with get_conn() as conn:
        pipelines = [dict(row) for row in conn.execute("SELECT * FROM pipelines WHERE status='online' AND schedule_enabled=1").fetchall()]
    for pipeline in pipelines:
        if should_run_schedule(pipeline.get("schedule", ""), pipeline.get("last_run_at"), now):
            pipeline["steps"] = json_load(pipeline.get("steps_json"), [])
            pipeline["quality_rules"] = json_load(pipeline.get("quality_rules_json"), [])
            connector = None
            if pipeline.get("source_connector_id"):
                with get_conn() as conn:
                    row = conn.execute("SELECT * FROM connectors WHERE id=?", (pipeline["source_connector_id"],)).fetchone()
                    connector = dict(row) if row else None
            result = execute_pipeline(pipeline, connector, trigger="schedule", user_id=pipeline.get("owner_id"))
            if result:
                results.append(result)
    return results
