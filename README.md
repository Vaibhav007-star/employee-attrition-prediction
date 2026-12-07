# Employee Attrition Prediction

> Roadmap #20 (Intermediate, Priority 3/5) — Class-balanced LogisticRegression Attrition Prediction over **1,470 IBM HR records** (`pavansubhasht/ibm-hr-analytics-attrition-dataset`), with live what-if retention simulation and a **Three.js 3D Attrition Risk Space**.

## Quickstart
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.attrition_model
uvicorn app:app --host 127.0.0.1 --port 8021
```

## Run Tests
```bash
python -m pytest -v
```
