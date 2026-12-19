from __future__ import annotations

import io
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST_DB = ROOT / "backend" / "data" / "test-api.db"
TEST_DB.parent.mkdir(parents=True, exist_ok=True)
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["TUNAN_DB_PATH"] = str(TEST_DB)
os.environ["TUNAN_SCHEDULER_ENABLED"] = "0"
os.environ["TUNAN_SECRET_KEY"] = "test-secret-key-for-tunan-api-suite"

from fastapi.testclient import TestClient

from app.main import app


def login(client: TestClient, username: str = "admin", password: str = "tunan2026") -> dict:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["data"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


with TestClient(app) as client:
    token = login(client)["token"]
    headers = auth_headers(token)

    def test_health_and_security_headers():
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "healthy"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "SAMEORIGIN"

    def test_auth_guard_and_wrong_password():
        assert client.get("/api/bootstrap").status_code == 401
        wrong = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
        assert wrong.status_code == 401
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["data"]["username"] == "admin"

    def test_bootstrap_has_etl_workspace_data():
        response = client.get("/api/bootstrap", headers=headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["overview"]["stats"]["pipelines_total"] >= 6
        assert len(data["connectors"]) >= 10
        assert len(data["pipelines"]) >= 6
        assert len(data["datasets"]) >= 5
        assert data["pipelines"][0]["steps"]

    def test_agent_plan_and_apply_creates_pipeline():
        plan_response = client.post(
            "/api/agent/plan",
            headers=headers,
            json={"prompt": "把订单数据按渠道汇总成每日经营日报，并检查 GMV 不为负数"},
        )
        assert plan_response.status_code == 200
        plan = plan_response.json()["data"]
        assert len(plan["steps"]) >= 5
        assert any(step["type"] == "quality" for step in plan["steps"])
        assert plan["quality_rules"]

        apply_response = client.post("/api/agent/apply", headers=headers, json={"plan": plan})
        assert apply_response.status_code == 200
        pipeline = apply_response.json()["data"]
        assert pipeline["name"] == plan["name"]
        assert pipeline["status"] == "draft"

        run_response = client.post(f"/api/pipelines/{pipeline['id']}/run", headers=headers, json={"trigger": "agent"})
        assert run_response.status_code == 200
        run = run_response.json()["data"]
        assert run["status"] == "success"
        assert run["rows_written"] > 0
        assert run["logs"]

    def test_csv_upload_and_pipeline_execution_with_quality_gate():
        csv_data = "order_id,amount,status,channel\nA001,199.5,已支付,小程序\nA002,88,已支付,抖音\nA002,88,已支付,抖音\nA003,-10,已支付,天猫\n"
        upload = client.post(
            "/api/connectors/upload",
            headers=headers,
            data={"name": "测试订单 CSV", "category": "文件"},
            files={"file": ("orders.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")},
        )
        assert upload.status_code == 200, upload.text
        connector = upload.json()["data"]
        assert connector["records_synced"] == 4

        pipeline_payload = {
            "name": "CSV 质量门测试",
            "description": "上传文件并执行去重与金额校验",
            "folder": "测试空间",
            "status": "draft",
            "schedule": "手动触发",
            "schedule_enabled": False,
            "mode": "batch",
            "tags": ["测试"],
            "source_connector_id": connector["id"],
            "target_name": "test_orders_clean",
            "steps": [
                {"id": "source", "type": "source", "name": "读取 CSV", "subtitle": "orders.csv", "config": {}},
                {"id": "dedupe", "type": "dedupe", "name": "订单去重", "subtitle": "order_id", "config": {"keys": ["order_id"]}},
                {"id": "cast", "type": "cast", "name": "金额转换", "subtitle": "decimal", "config": {"field": "amount", "to": "decimal"}},
                {"id": "quality", "type": "quality", "name": "质量门", "subtitle": "唯一且非负", "config": {}},
                {"id": "sink", "type": "sink", "name": "写入结果", "subtitle": "test_orders_clean", "config": {"target": "test_orders_clean"}},
            ],
            "quality_rules": [
                {"field": "order_id", "rule": "unique", "level": "error"},
                {"field": "amount", "rule": "min", "value": 0, "level": "error"},
            ],
        }
        create = client.post("/api/pipelines", headers=headers, json=pipeline_payload)
        assert create.status_code == 200, create.text
        pipeline_id = create.json()["data"]["id"]
        run = client.post(f"/api/pipelines/{pipeline_id}/run", headers=headers).json()["data"]
        assert run["status"] == "success"
        assert run["rows_read"] == 4
        assert run["rows_written"] == 2
        assert run["rows_rejected"] == 2
        assert run["quality_score"] < 100

    def test_dataset_catalog_and_regular_user_permissions():
        datasets = client.get("/api/datasets", headers=headers).json()["data"]
        assert datasets
        detail = client.get(f"/api/datasets/{datasets[0]['id']}", headers=headers)
        assert detail.status_code == 200
        assert "columns" in detail.json()["data"]

        user = login(client, "analyst", "tunan2026")
        user_headers = auth_headers(user["token"])
        forbidden = client.get("/api/admin/audit", headers=user_headers)
        assert forbidden.status_code == 403
        admin_audit = client.get("/api/admin/audit", headers=headers)
        assert admin_audit.status_code == 200
        assert len(admin_audit.json()["data"]) >= 4
