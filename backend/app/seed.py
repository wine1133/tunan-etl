from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .auth import hash_password
from .database import get_conn, json_dump, utcnow
from .services.engine import _source_rows, infer_columns


def _step(step_id: str, kind: str, name: str, subtitle: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"id": step_id, "type": kind, "name": name, "subtitle": subtitle, "config": config or {}}


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def seed_database(force: bool = False) -> None:
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count and not force:
            return
        if force:
            for table in (
                "audit_logs", "agent_messages", "agent_sessions", "dataset_rows", "datasets",
                "pipeline_runs", "pipelines", "connectors", "users",
            ):
                conn.execute(f"DELETE FROM {table}")
            conn.execute("DELETE FROM sqlite_sequence")

        now = datetime.now(timezone.utc)
        created = _iso(now - timedelta(days=18))
        users = [
            ("admin", "兔南管理员", "ADMIN", "#2038F5", "tunan2026"),
            ("analyst", "数据架构师", "USER", "#FF5B2E", "tunan2026"),
            ("operator", "值班工程师", "USER", "#13A36B", "tunan2026"),
        ]
        for username, nickname, role, color, password in users:
            conn.execute(
                "INSERT INTO users (username, password_hash, nickname, role, avatar_color, status, created_at) VALUES (?, ?, ?, ?, ?, 'ACTIVE', ?)",
                (username, hash_password(password), nickname, role, color, created),
            )
        admin_id = conn.execute("SELECT id FROM users WHERE username='admin'").fetchone()[0]

        connectors_data = [
            ("MySQL · 订单主库", "MySQL", "数据库", "核心交易库，包含订单、履约与退款明细。", "connected", "database", "#2038F5", 98, 18_420_000, 3),
            ("抖音电商 API", "REST API", "应用接口", "实时拉取抖音店铺订单、售后与商品数据。", "connected", "api", "#0D1321", 96, 6_830_000, 8),
            ("飞书多维表格", "Feishu", "协同办公", "同步审批、采购与运营台账。", "connected", "sheet", "#13A36B", 100, 820_000, 14),
            ("企业微信客户", "WeCom", "CRM", "客户标签、企微好友关系与跟进记录。", "connected", "users", "#16A6D9", 97, 1_260_000, 11),
            ("阿里云 OSS · 财务台账", "OSS", "对象存储", "账单、对账单与财务归档文件。", "connected", "cloud", "#FF8A1F", 94, 3_570_000, 19),
            ("Kafka 行为流", "Kafka", "消息队列", "App 与小程序实时埋点事件流。", "connected", "stream", "#6B4EFF", 99, 42_700_000, 1),
            ("PostgreSQL · 分析数仓", "PostgreSQL", "数据库", "面向 BI 与分析的汇总数据层。", "connected", "database", "#2F6FED", 99, 9_240_000, 2),
            ("SAP ERP", "SAP", "ERP", "采购、库存与供应商主数据。", "degraded", "cpu", "#5E6A80", 72, 540_000, 26),
            ("微信支付账单", "WeChat Pay", "支付", "支付流水、退款与结算对账单。", "connected", "wallet", "#08A85C", 95, 4_120_000, 6),
            ("线下 CSV 台账", "CSV", "文件", "手工上传的表格与台账文件，可即时预览与转换。", "connected", "file", "#E14B4B", 100, 168_000, 4),
        ]
        connector_ids: dict[str, int] = {}
        for item in connectors_data:
            name, kind, category, description, status, icon_key, color, health, records, timedelta_hours = item
            cur = conn.execute(
                """INSERT INTO connectors (name, type, category, description, status, icon_key, color, config_json, owner_id,
                last_sync_at, health_score, records_synced, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, '{}', ?, ?, ?, ?, ?, ?)""",
                (name, kind, category, description, status, icon_key, color, admin_id, _iso(now - timedelta(hours=timedelta_hours)), health, records, created, _iso(now - timedelta(hours=timedelta_hours))),
            )
            connector_ids[name] = int(cur.lastrowid)

        pipelines_data = [
            {
                "name": "订单履约实时同步", "description": "订单主库增量抽取、语义映射、质量校验后进入订单明细层。", "folder": "交易域",
                "status": "online", "schedule": "*/5 * * * *", "schedule_enabled": 1, "mode": "stream", "tags": ["核心", "实时", "订单"],
                "connector": "MySQL · 订单主库", "target": "dwd_order_fulfillment", "success_rate": 99.82, "avg": 4280,
                "steps": [
                    _step("source", "source", "读取 · MySQL 订单主库", "增量 CDC · orders", {"object": "orders"}),
                    _step("agent-map", "agent_map", "Agent 语义映射", "统一 10 个业务字段命名", {"mapping": {"order_id": "order_id", "customer_name": "customer_name", "amount": "order_amount", "channel": "channel_name"}}),
                    _step("filter", "filter", "过滤无效订单", "只保留已支付 / 已发货 / 已完成", {"field": "status", "op": "in", "value": ["已支付", "已发货", "已完成"]}),
                    _step("cast", "cast", "金额精度修正", "统一为两位小数", {"field": "order_amount", "to": "decimal"}),
                    _step("derive", "derive", "生成客单分桶", "按金额切分四档", {"field": "order_tier", "operation": "bucket", "source": "order_amount", "cuts": [100, 500, 1000], "labels": ["低客单", "中客单", "高客单", "超高客单"]}),
                    _step("dedupe", "dedupe", "订单主键去重", "保证微批幂等", {"keys": ["order_id"]}),
                    _step("quality", "quality", "质量门", "主键唯一 · 金额非负 · 渠道非空", {}),
                    _step("sink", "sink", "写入订单明细层", "dwd_order_fulfillment", {"target": "dwd_order_fulfillment"}),
                ],
                "rules": [
                    {"field": "order_id", "rule": "not_null", "level": "error"}, {"field": "order_id", "rule": "unique", "level": "error"},
                    {"field": "order_amount", "rule": "min", "value": 0, "level": "error"}, {"field": "channel_name", "rule": "not_null", "level": "warn"},
                ],
            },
            {
                "name": "抖音订单入湖", "description": "拉取抖音店铺订单，展平渠道字段并写入湖仓 ADS 层。", "folder": "渠道域",
                "status": "online", "schedule": "*/15 * * * *", "schedule_enabled": 1, "mode": "batch", "tags": ["抖音", "入湖"],
                "connector": "抖音电商 API", "target": "ads_douyin_orders", "success_rate": 98.6, "avg": 6720,
                "steps": [
                    _step("source", "source", "读取 · 抖音电商 API", "拉取增量订单", {"object": "orders"}),
                    _step("agent-map", "agent_map", "Agent 字段对齐", "统一订单与渠道口径", {"mapping": {"amount": "order_amount", "channel": "channel_name"}}),
                    _step("filter", "filter", "去除取消订单", "保留已支付 / 已发货 / 已完成", {"field": "status", "op": "in", "value": ["已支付", "已发货", "已完成"]}),
                    _step("dedupe", "dedupe", "订单幂等去重", "按 order_id 去重", {"keys": ["order_id"]}),
                    _step("quality", "quality", "渠道质量门", "金额与订单号校验", {}),
                    _step("sink", "sink", "写入湖仓", "ads_douyin_orders", {"target": "ads_douyin_orders"}),
                ],
                "rules": [{"field": "order_id", "rule": "unique", "level": "error"}, {"field": "order_amount", "rule": "min", "value": 0, "level": "error"}],
            },
            {
                "name": "客户 360 标签融合", "description": "融合客户主数据与企业微信标签，输出 CRM 可直接消费的客户 360 宽表。", "folder": "客户域",
                "status": "online", "schedule": "0 3 * * *", "schedule_enabled": 1, "mode": "agent", "tags": ["客户 360", "Agent 编排"],
                "connector": "企业微信客户", "target": "dws_customer_360", "success_rate": 100, "avg": 8920,
                "steps": [
                    _step("source", "source", "读取 · 企业微信客户", "抽取会员与标签", {"object": "customers"}),
                    _step("agent-map", "agent_map", "Agent 语义映射", "统一客户字段命名", {"mapping": {"level": "member_level", "total_spend": "lifetime_value"}}),
                    _step("dedupe", "dedupe", "身份归一", "按 customer_id 去重", {"keys": ["customer_id"]}),
                    _step("derive", "derive", "客户价值分层", "按累计消费生成价值分桶", {"field": "value_tier", "operation": "bucket", "source": "lifetime_value", "cuts": [500, 2000, 8000], "labels": ["潜力客", "成长客", "高价值", "黑金客"]}),
                    _step("quality", "quality", "质量门", "主键唯一 · 金额非负", {}),
                    _step("sink", "sink", "写入客户 360", "dws_customer_360", {"target": "dws_customer_360"}),
                ],
                "rules": [{"field": "customer_id", "rule": "unique", "level": "error"}, {"field": "customer_name", "rule": "not_null", "level": "warn"}, {"field": "lifetime_value", "rule": "min", "value": 0, "level": "warn"}],
            },
            {
                "name": "每日经营日报", "description": "每天 08:00 聚合渠道订单与 GMV，生成经营日报底表。", "folder": "经营分析",
                "status": "online", "schedule": "0 8 * * *", "schedule_enabled": 1, "mode": "batch", "tags": ["日报", "经营"],
                "connector": "MySQL · 订单主库", "target": "ads_daily_business", "success_rate": 97.4, "avg": 3150,
                "steps": [
                    _step("source", "source", "读取 · MySQL 订单主库", "抽取订单明细", {"object": "orders"}),
                    _step("agent-map", "agent_map", "Agent 口径对齐", "金额与渠道字段标准化", {"mapping": {"amount": "order_amount", "channel": "channel_name"}}),
                    _step("filter", "filter", "过滤无效订单", "保留已支付 / 已发货 / 已完成", {"field": "status", "op": "in", "value": ["已支付", "已发货", "已完成"]}),
                    _step("aggregate", "aggregate", "聚合经营指标", "按渠道汇总 GMV", {"group_by": ["channel_name"], "metric": "order_amount", "op": "sum", "as": "gmv"}),
                    _step("quality", "quality", "质量门", "渠道非空 · GMV 非负", {}),
                    _step("sink", "sink", "写入经营日报表", "ads_daily_business", {"target": "ads_daily_business"}),
                ],
                "rules": [{"field": "channel_name", "rule": "not_null", "level": "error"}, {"field": "gmv", "rule": "min", "value": 0, "level": "error"}],
            },
            {
                "name": "行为事件实时清洗", "description": "消费 Kafka 埋点事件，完成幂等去重、类型修正与标准明细落湖。", "folder": "行为域",
                "status": "online", "schedule": "*/5 * * * *", "schedule_enabled": 1, "mode": "stream", "tags": ["Kafka", "实时"],
                "connector": "Kafka 行为流", "target": "dwd_user_event_stream", "success_rate": 99.1, "avg": 1860,
                "steps": [
                    _step("source", "source", "读取 · Kafka 行为流", "消费 user_events", {"topic": "user_events"}),
                    _step("agent-map", "agent_map", "Agent 语义识别", "统一主键与时间字段", {"mapping": {"event_time": "event_at", "user_id": "member_id"}}),
                    _step("dedupe", "dedupe", "事件幂等去重", "按 event_id 精确去重", {"keys": ["event_id"]}),
                    _step("cast", "cast", "时长类型修正", "duration_sec → integer", {"field": "duration_sec", "to": "integer"}),
                    _step("quality", "quality", "质量门", "事件主键唯一 · 时长非负", {}),
                    _step("sink", "sink", "写入行为明细层", "dwd_user_event_stream", {"target": "dwd_user_event_stream"}),
                ],
                "rules": [{"field": "event_id", "rule": "unique", "level": "error"}, {"field": "duration_sec", "rule": "min", "value": 0, "level": "warn"}],
            },
            {
                "name": "财务退款台账清洗", "description": "清洗支付账单与退款记录，脱敏后进入财务对账底表。", "folder": "财务域",
                "status": "paused", "schedule": "0 2 * * *", "schedule_enabled": 0, "mode": "batch", "tags": ["财务", "草稿"],
                "connector": "微信支付账单", "target": "dwd_finance_refund", "success_rate": 95.2, "avg": 2340,
                "steps": [
                    _step("source", "source", "读取 · 微信支付账单", "抽取支付与退款流水", {"object": "payments"}),
                    _step("filter", "filter", "筛选异常流水", "聚焦已退款与待确认", {"field": "status", "op": "in", "value": ["已退款", "待确认"]}),
                    _step("cast", "cast", "金额精度修正", "统一两位小数", {"field": "amount", "to": "decimal"}),
                    _step("dedupe", "dedupe", "流水去重", "按 payment_id 去重", {"keys": ["payment_id"]}),
                    _step("sink", "sink", "写入财务底表", "dwd_finance_refund", {"target": "dwd_finance_refund"}),
                ],
                "rules": [{"field": "payment_id", "rule": "unique", "level": "error"}],
            },
        ]
        pipeline_ids: dict[str, int] = {}
        pipeline_modes: dict[str, str] = {}
        for idx, item in enumerate(pipelines_data):
            last_run = now - timedelta(minutes=(idx + 1) * 17 + 3)
            cur = conn.execute(
                """INSERT INTO pipelines (name, description, folder, owner_id, status, schedule, schedule_enabled, mode, tags_json,
                source_connector_id, target_name, steps_json, quality_rules_json, last_run_at, last_run_status, success_rate, avg_duration_ms, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'success', ?, ?, ?, ?)""",
                (
                    item["name"], item["description"], item["folder"], admin_id, item["status"], item["schedule"], item["schedule_enabled"],
                    item["mode"], json_dump(item["tags"]), connector_ids[item["connector"]], item["target"], json_dump(item["steps"]), json_dump(item["rules"]),
                    _iso(last_run), item["success_rate"], item["avg"], _iso(now - timedelta(days=14 - idx)), _iso(last_run),
                ),
            )
            pipeline_ids[item["name"]] = int(cur.lastrowid)
            pipeline_modes[item["name"]] = item["mode"]

        # Seed run history with realistic observability data.
        run_specs = [
            ("订单履约实时同步", "schedule", "success", 4280, 56000, 55364, 636, 98.2, 0.8),
            ("订单履约实时同步", "schedule", "success", 3910, 49200, 48910, 290, 99.1, 2.0),
            ("客户 360 标签融合", "schedule", "success", 8920, 12480, 12480, 0, 100.0, 3.1),
            ("抖音订单入湖", "api", "success", 6710, 18340, 18106, 234, 97.6, 4.3),
            ("行为事件实时清洗", "schedule", "success", 1870, 184200, 183920, 280, 99.4, 5.2),
            ("每日经营日报", "schedule", "success", 3150, 56000, 56, 0, 100.0, 6.0),
            ("抖音订单入湖", "schedule", "failed", 15000, 0, 0, 0, 0.0, 7.8),
            ("客户 360 标签融合", "agent", "success", 8010, 11400, 11400, 0, 100.0, 9.4),
            ("订单履约实时同步", "schedule", "success", 4120, 53800, 53110, 690, 97.8, 11.6),
            ("行为事件实时清洗", "schedule", "success", 2040, 201300, 200870, 430, 98.6, 13.2),
            ("每日经营日报", "schedule", "success", 3410, 55900, 56, 0, 100.0, 25.7),
            ("抖音订单入湖", "api", "success", 7200, 19120, 18879, 241, 96.9, 27.4),
            ("订单履约实时同步", "manual", "success", 3900, 45600, 45502, 98, 100.0, 29.0),
            ("财务退款台账清洗", "manual", "failed", 2800, 0, 0, 0, 0.0, 31.5),
        ]
        for name, trigger, status, duration, read, written, rejected, quality, hours_ago in run_specs:
            started = now - timedelta(hours=hours_ago)
            finished = started + timedelta(milliseconds=duration)
            pipeline_id = pipeline_ids[name]
            error = "连接器超时：上游 API 在 10 秒内没有响应" if status == "failed" else ""
            logs = [
                {"time": _iso(started), "step": "读取数据源", "level": "success", "message": f"读取 {read:,} 行", "duration_ms": int(duration * 0.35)},
                {"time": _iso(started + timedelta(milliseconds=int(duration * 0.35))), "step": "Agent 语义映射", "level": "success", "message": "字段映射完成，0 个冲突", "duration_ms": int(duration * 0.25)},
            ]
            if status == "failed":
                logs.append({"time": _iso(finished), "step": "写入目标", "level": "error", "message": error, "duration_ms": int(duration * 0.4)})
            else:
                logs.append({"time": _iso(started + timedelta(milliseconds=int(duration * 0.6))), "step": "转换与质量门", "level": "success", "message": f"质量得分 {quality}，拦截 {rejected:,} 行", "duration_ms": int(duration * 0.25)})
                logs.append({"time": _iso(finished), "step": "写入目标", "level": "success", "message": f"写入 {written:,} 行", "duration_ms": int(duration * 0.15)})
            conn.execute(
                """INSERT INTO pipeline_runs (pipeline_id, trigger, status, started_at, finished_at, duration_ms, rows_read, rows_written,
                rows_rejected, bytes_processed, quality_score, logs_json, error_message, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (pipeline_id, trigger, status, _iso(started), _iso(finished), duration, read, written, rejected, int(written * 128), quality, json_dump(logs), error, admin_id),
            )

        # Seed catalog datasets, using real sample rows from the connector generators.
        dataset_specs = [
            ("订单履约明细", "dwd_order_fulfillment", "统一清洗后的订单明细，覆盖履约与金额字段。", "交易域", "MySQL · 订单主库", "订单履约实时同步", 56, 98.2, ["MySQL · 订单主库", "订单履约实时同步"]),
            ("抖音渠道订单", "ads_douyin_orders", "抖音店铺标准订单，已过滤取消单并去重。", "渠道域", "抖音电商 API", "抖音订单入湖", 48, 97.6, ["抖音电商 API", "抖音订单入湖"]),
            ("客户 360 宽表", "dws_customer_360", "客户标签、价值分层与活跃信息的一站式视图。", "客户域", "企业微信客户", "客户 360 标签融合", 48, 100.0, ["企业微信客户", "客户 360 标签融合", "CRM 标签"]),
            ("每日经营指标", "ads_daily_business", "按渠道聚合的订单数与 GMV，供经营日报使用。", "经营分析", "MySQL · 订单主库", "每日经营日报", 5, 100.0, ["MySQL · 订单主库", "每日经营日报"]),
            ("行为事件明细", "dwd_user_event_stream", "App / 小程序实时埋点事件标准明细。", "行为域", "Kafka 行为流", "行为事件实时清洗", 64, 99.4, ["Kafka 行为流", "行为事件实时清洗"]),
        ]
        for idx, (name, table_name, description, domain, connector_name, pipeline_name, row_count, quality, lineage_sources) in enumerate(dataset_specs):
            connector = {"id": connector_ids[connector_name], "name": connector_name, "type": connector_ids and connector_name.split(" · ")[0], "config_json": "{}"}
            rows = _source_rows(connector)[:8]
            if table_name == "ads_daily_business":
                rows = [
                    {"channel_name": "小程序", "gmv": 18420.5}, {"channel_name": "抖音", "gmv": 15680.0},
                    {"channel_name": "天猫", "gmv": 12840.2}, {"channel_name": "线下门店", "gmv": 9610.8}, {"channel_name": "企业微信", "gmv": 7288.4},
                ]
            elif table_name == "dws_customer_360":
                rows = [
                    {"customer_id": "C10001", "customer_name": "陈知夏", "member_level": "金卡", "city": "上海", "lifetime_value": 12680.0, "value_tier": "黑金客", "last_active": "2026-12-18"},
                    {"customer_id": "C10002", "customer_name": "林一诺", "member_level": "银卡", "city": "杭州", "lifetime_value": 3280.5, "value_tier": "高价值", "last_active": "2026-12-17"},
                    {"customer_id": "C10003", "customer_name": "周嘉禾", "member_level": "普通", "city": "成都", "lifetime_value": 680.0, "value_tier": "成长客", "last_active": "2026-12-16"},
                    {"customer_id": "C10004", "customer_name": "许清和", "member_level": "黑金", "city": "深圳", "lifetime_value": 15820.0, "value_tier": "黑金客", "last_active": "2026-12-18"},
                ]
            columns = infer_columns(rows)
            fresh = now - timedelta(minutes=8 + idx * 23)
            lineage = {"sources": lineage_sources[:-1], "pipeline": pipeline_name, "target": table_name, "steps": [s["name"] for s in next(p["steps"] for p in pipelines_data if p["name"] == pipeline_name)]}
            cur = conn.execute(
                """INSERT INTO datasets (name, table_name, description, domain, owner_id, source_connector_id, pipeline_id, rows_count,
                columns_json, sample_json, quality_score, freshness_at, lineage_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, table_name, description, domain, admin_id, connector_ids[connector_name], pipeline_ids[pipeline_name], row_count, json_dump(columns), json_dump(rows[:8]), quality, _iso(fresh), json_dump(lineage), _iso(now - timedelta(days=12 - idx)), _iso(fresh)),
            )
            dataset_id = int(cur.lastrowid)
            for row in rows[:8]:
                conn.execute("INSERT INTO dataset_rows (dataset_id, row_json, created_at) VALUES (?, ?, ?)", (dataset_id, json_dump(row), _iso(fresh)))

        # Seed a short Agent conversation for a lived-in workspace.
        cur = conn.execute("INSERT INTO agent_sessions (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)", (admin_id, "客户 360 标签融合", _iso(now - timedelta(hours=6)), _iso(now - timedelta(hours=6))))
        session_id = int(cur.lastrowid)
        conn.execute("INSERT INTO agent_messages (session_id, role, content, created_at) VALUES (?, 'user', ?, ?)", (session_id, "把企业微信客户和订单数据合成一张客户 360 宽表，按消费金额分层。", _iso(now - timedelta(hours=6))))
        conn.execute("INSERT INTO agent_messages (session_id, role, content, plan_json, created_at) VALUES (?, 'assistant', ?, ?, ?)", (session_id, "已生成 6 个节点的客户 360 流水线，并加入主键唯一与金额范围检查。", "{}", _iso(now - timedelta(hours=5, minutes=58))))

        audit_events = [
            ("connector.test", "connector", connector_ids["MySQL · 订单主库"], "连接测试通过，延迟 32ms"),
            ("pipeline.update", "pipeline", pipeline_ids["订单履约实时同步"], "Agent 优化了金额精度转换节点"),
            ("agent.plan", "pipeline", pipeline_ids["客户 360 标签融合"], "Agent 生成客户 360 流水线计划"),
            ("pipeline.run", "pipeline", pipeline_ids["每日经营日报"], "定时运行成功，写入 56 行汇总数据"),
        ]
        for idx, (action, resource_type, resource_id, detail) in enumerate(audit_events):
            conn.execute(
                "INSERT INTO audit_logs (user_id, action, resource_type, resource_id, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (admin_id, action, resource_type, resource_id, detail, _iso(now - timedelta(minutes=22 + idx * 47))),
            )


if __name__ == "__main__":
    from .database import init_db
    init_db()
    seed_database(force=True)
    print("Tunan database seeded.")
