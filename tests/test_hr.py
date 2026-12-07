"""Tests for Employee Attrition Prediction."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app import app


def test_health() -> None:
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200


def test_attrition_when_trained() -> None:
    proc_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
    if not (proc_dir / "attrition_model.pkl").exists():
        return
    client = TestClient(app)
    m = client.get("/api/metrics")
    assert m.status_code == 200
    assert m.json()["roc_auc"] > 0.78

    sim = client.post("/api/simulate", json={"Age": 26, "MonthlyIncome": 2500, "YearsAtCompany": 1, "OverTime": "Yes"})
    assert sim.status_code == 200
    assert sim.json()["risk_band"] in {"LOW", "MEDIUM", "HIGH"}
