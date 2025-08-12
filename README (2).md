# Bumblebeat Sentinel — Non‑Acoustic (Streamlit)

A Streamlit app that computes a **0–100 heart‑wellness trend score** from:
- VO₂ Max
- Resting Heart Rate
- HRV (RMSSD)
- Systolic / Diastolic Blood Pressure
- Weekly Activity Minutes

It tracks a **single daily score** and shows a **30‑day trajectory chart**.

> **Disclaimer:** Not a medical device. For general wellness only.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501).

## Features
- **Baseline setup (sidebar):** set your personal starting values and save them.
- **Daily entry:** input today's values, view the **0–100 score**, and click **Save**.
- **30‑day history:** automatically keeps the last 30 days in `sentinel_history.csv`.
- **Trajectory chart:** a single matplotlib line chart (no special colors) of your daily score.

## How the score works
- Higher is better: VO₂ Max, HRV, Activity Minutes  
- Lower is better: Resting HR, Systolic BP, Diastolic BP  
- Each metric contributes via normalized change vs baseline (clamped to [-1, +1]).
- Weighted sum is centered at **50** and clamped to **0–100**.

## Notes
- All computation is local; no external APIs.
- Data persists in two local files:
  - `baseline.json` (your baseline metrics)
  - `sentinel_history.csv` (date + score, last 30 days kept)
- This app intentionally uses general‑wellness framing and avoids any disease claims.
