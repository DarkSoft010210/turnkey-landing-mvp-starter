from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.server import app

client = TestClient(app)


def test_landing_quote_and_lead_capture() -> None:
    assert client.get("/").status_code == 200
    q = client.post("/api/quote", json={"service": "ai_rag", "include_deploy": True, "urgent": True})
    assert q.status_code == 200 and q.json()["estimated_usd"] == 375

    sub = client.post("/api/leads", json={"name": "Alex", "contact": "@alex_ceo", "project_brief": "Need an AI support bot with FastAPI backend"})
    assert sub.status_code == 200 and sub.json()["ok"] is True
    summary = client.get("/api/leads").json()
    assert summary["count"] >= 1
    assert set(summary) == {"count"}
