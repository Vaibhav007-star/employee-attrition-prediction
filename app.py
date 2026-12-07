"""FastAPI backend for Employee Attrition Prediction."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.attrition_model import AttritionPredictor

PROJECT_ROOT = Path(__file__).resolve().parent
PROC_DIR = PROJECT_ROOT / "data" / "processed"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
STATIC_DIR = PROJECT_ROOT / "static"

app = FastAPI(title="Employee Attrition Prediction", version="1.0.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_PRED: AttritionPredictor | None = None


def get_pred() -> AttritionPredictor:
    global _PRED
    if _PRED is None:
        if not (PROC_DIR / "attrition_model.pkl").exists():
            raise HTTPException(status_code=503, detail="Attrition model not trained yet.")
        _PRED = AttritionPredictor(PROC_DIR)
    return _PRED


class SimRequest(BaseModel):
    Age: int = Field(30, ge=18, le=70)
    MonthlyIncome: int = Field(4500, ge=1000, le=25000)
    YearsAtCompany: int = Field(3, ge=0, le=40)
    JobSatisfaction: int = Field(3, ge=1, le=4)
    WorkLifeBalance: int = Field(3, ge=1, le=4)
    OverTime: str = Field("Yes")
    JobRole: str = Field("Sales Representative")


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((TEMPLATES_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/metrics")
def metrics() -> Any:
    return json.loads((PROC_DIR / "metrics.json").read_text(encoding="utf-8"))


@app.get("/api/employees")
def employees() -> Any:
    return json.loads((PROC_DIR / "employees.json").read_text(encoding="utf-8"))


@app.post("/api/simulate")
def simulate(req: SimRequest) -> dict[str, Any]:
    return get_pred().predict(req.model_dump())
