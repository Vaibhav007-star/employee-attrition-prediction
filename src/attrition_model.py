"""IBM HR Employee Attrition classification, EDA, and live what-if simulator."""

from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUM_COLS = [
    "Age",
    "DailyRate",
    "DistanceFromHome",
    "EnvironmentSatisfaction",
    "JobInvolvement",
    "JobLevel",
    "JobSatisfaction",
    "MonthlyIncome",
    "NumCompaniesWorked",
    "PercentSalaryHike",
    "RelationshipSatisfaction",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
]
CAT_COLS = ["BusinessTravel", "Department", "EducationField", "Gender", "JobRole", "MaritalStatus", "OverTime"]


def train_attrition(project_root: Path) -> dict[str, Any]:
    raw_csv = project_root / "data" / "raw" / "hr" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
    proc_dir = project_root / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_csv)
    y = (df["Attrition"] == "Yes").astype(int)
    X = df[NUM_COLS + CAT_COLS]

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), NUM_COLS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
        ]
    )
    pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))])
    pipe.fit(X_tr, y_tr)

    probs = pipe.predict_proba(X_te)[:, 1]
    preds = (probs >= 0.5).astype(int)
    all_probs = pipe.predict_proba(X)[:, 1]

    # Top drivers
    feat_names = pipe.named_steps["pre"].get_feature_names_out()
    coefs = pipe.named_steps["clf"].coef_[0]
    top_idx = np.argsort(np.abs(coefs))[-10:][::-1]
    drivers = [{"feature": str(feat_names[i]).split("__", 1)[-1], "coef": round(float(coefs[i]), 3)} for i in top_idx]

    # EDA breakdowns
    overtime_rates = df.groupby("OverTime")["Attrition"].apply(lambda s: round(float((s == "Yes").mean()), 4)).to_dict()
    dept_rates = df.groupby("Department")["Attrition"].apply(lambda s: round(float((s == "Yes").mean()), 4)).to_dict()
    role_rates = df.groupby("JobRole")["Attrition"].apply(lambda s: round(float((s == "Yes").mean()), 4)).sort_values(ascending=False).to_dict()

    # 3D Risk Space: YearsAtCompany x MonthlyIncome x AttritionRisk
    employees = []
    max_yrs = max(float(df["YearsAtCompany"].max()), 1.0)
    max_inc = max(float(df["MonthlyIncome"].max()), 1.0)
    for idx, row in enumerate(df.itertuples(index=False)):
        risk = float(all_probs[idx])
        employees.append(
            {
                "id": int(row.EmployeeNumber),
                "role": str(row.JobRole),
                "dept": str(row.Department),
                "overtime": str(row.OverTime),
                "income": int(row.MonthlyIncome),
                "years": int(row.YearsAtCompany),
                "attrition": str(row.Attrition),
                "risk": round(risk, 4),
                "xyz": [
                    round((row.YearsAtCompany / max_yrs - 0.5) * 4.6, 4),
                    round((row.MonthlyIncome / max_inc - 0.5) * 4.2, 4),
                    round((risk - 0.5) * 4.2, 4),
                ],
            }
        )

    with (proc_dir / "attrition_model.pkl").open("wb") as f:
        pickle.dump({"pipeline": pipe, "defaults": df[NUM_COLS + CAT_COLS].mode().iloc[0].to_dict()}, f)
    (proc_dir / "employees.json").write_text(json.dumps(employees), encoding="utf-8")

    metrics = {
        "total_employees": int(len(df)),
        "attrition_rate": round(float(y.mean()), 4),
        "roc_auc": round(float(roc_auc_score(y_te, probs)), 4),
        "recall": round(float(recall_score(y_te, preds)), 4),
        "accuracy": round(float(accuracy_score(y_te, preds)), 4),
        "f1": round(float(f1_score(y_te, preds)), 4),
        "overtime_rates": overtime_rates,
        "dept_rates": dept_rates,
        "role_rates": role_rates,
        "top_drivers": drivers,
    }
    (proc_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


class AttritionPredictor:
    def __init__(self, proc_dir: Path) -> None:
        with (proc_dir / "attrition_model.pkl").open("rb") as f:
            b = pickle.load(f)
        self.pipe: Pipeline = b["pipeline"]
        self.defaults: dict[str, Any] = b["defaults"]

    def predict(self, overrides: dict[str, Any]) -> dict[str, Any]:
        row = {**self.defaults, **overrides}
        prob = float(self.pipe.predict_proba(pd.DataFrame([row]))[0, 1])
        band = "HIGH" if prob >= 0.6 else ("MEDIUM" if prob >= 0.35 else "LOW")
        return {"attrition_probability": round(prob, 4), "risk_band": band}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(train_attrition(root), indent=2))
