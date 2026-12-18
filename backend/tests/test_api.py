from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

# Configure an isolated database and deterministic local fallback before importing the app.
_TEST_DATA = tempfile.mkdtemp(prefix="deepline-test-")
os.environ["GRAPHRAG_DATA_DIR"] = _TEST_DATA
os.environ.pop("DEEPSEEK_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def test_end_to_end_core_flows():
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["data"]["status"] == "healthy"

        login = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert login.status_code == 200
        user = login.json()["data"]
        assert user["role"] == "ADMIN"
        headers = {"token": user["token"]}

        overview = client.get("/api/overview").json()["data"]
        assert overview["stats"]["documents"] >= 5
        assert overview["stats"]["entities"] >= 50
        assert len(overview["graph"]["nodes"]) >= 10
        names = [node["name"] for node in overview["graph"]["nodes"]]
        assert len(names) == len(set(names)), "graph overview should merge duplicate entity names across KBs"

        graph = client.get("/api/graph?limit=60").json()["data"]
        assert len(graph["nodes"]) >= 30
        assert len(graph["links"]) >= 40

        docs = client.get("/api/documents").json()["data"]
        assert len(docs) >= 5
        detail = client.get(f"/api/documents/{docs[-1]['id']}").json()["data"]
        assert detail["elements"] and detail["chunks"]

        # QA SSE stream returns citations and terminates with a done event.
        stream = client.post(
            "/api/qa/ask",
            headers=headers,
            json={"question": "离心泵轴承温度超过多少需要停机？"},
        )
        assert stream.status_code == 200
        assert "event: references" in stream.text
        assert "event: done" in stream.text
        assert "[E" in stream.text

        # One-click ingest of a new plain-text manual.
        payload = "## 第 1 页\n液压站巡检\n\n液压系统由液压泵、油箱和压力传感器组成。压力不足时应停机检查泄漏和泵体。"
        upload = client.post(
            "/api/documents/upload",
            headers=headers,
            files={"file": ("hydraulic.md", payload.encode("utf-8"), "text/markdown")},
            data={"kb_id": "1", "name": "液压站巡检速查"},
        )
        assert upload.status_code == 200, upload.text
        uploaded = upload.json()["data"]
        assert uploaded["process_stage"] == "已完成"
        assert uploaded["progress"] == 100
        assert client.get(f"/api/documents/{uploaded['id']}").json()["data"]["chunks"]

        # Research task runs in a background thread and persists report + evidence artifacts.
        created = client.post(
            "/api/research/tasks",
            headers=headers,
            json={
                "title": "空压机过热研究",
                "question": "总结螺杆空压机排气温度过高的原因与检查步骤。",
                "document_ids": [],
                "report_format": "deep",
            },
        )
        assert created.status_code == 200, created.text
        task_id = created.json()["data"]["id"]
        final = None
        for _ in range(40):
            detail_resp = client.get(f"/api/research/tasks/{task_id}", headers=headers)
            assert detail_resp.status_code == 200
            final = detail_resp.json()["data"]
            if final["status"] in ("已完成", "失败"):
                break
            time.sleep(0.2)
        assert final and final["status"] == "已完成", final
        assert final["report_md"] and final["evidence"] and len(final["artifacts"]) >= 2
        assert "[E" in final["report_md"]

        admin = client.get("/api/admin/summary", headers=headers).json()["data"]
        assert admin["counts"]["documents"] >= 6
        assert admin["counts"]["runs"] >= 2

        registered = client.post("/api/auth/register", json={"username": "tester", "password": "tester123", "nickname": "测试员"})
        assert registered.status_code == 200
        denied = client.get("/api/admin/summary", headers={"token": client.post("/api/auth/login", json={"username": "tester", "password": "tester123"}).json()["data"]["token"]})
        assert denied.status_code == 403
