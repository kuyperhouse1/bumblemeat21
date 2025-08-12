import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from datetime import date, datetime

# -----------------------------
# Bumblebeat Sentinel (Streamlit)
# Non-acoustic, wellness-only
# 30-day score tracking + chart
# -----------------------------

st.set_page_config(page_title="Bumblebeat Sentinel (Non-Acoustic)", page_icon="💚")

# ---- Persistence files ----
HISTORY_CSV = "sentinel_history.csv"
BASELINE_JSON = "baseline.json"

# ---- Scoring configuration ----
WEIGHTS = {
    "VO2_MAX": 0.25,
    "RHR":     0.20,
    "HRV":     0.20,
    "SBP":     0.15,
    "DBP":     0.10,
    "ACT_MIN": 0.10,
}
HIGHER_IS_BETTER = {
    "VO2_MAX": True,
    "RHR":     False,
    "HRV":     True,
    "SBP":     False,
    "DBP":     False,
    "ACT_MIN": True,
}
LABELS = {
    "VO2_MAX": ("VO₂ Max", "ml/kg/min", 10.0, 80.0),
    "RHR":     ("Resting HR", "bpm",     30.0, 120.0),
    "HRV":     ("HRV (RMSSD)", "ms",      5.0, 200.0),
    "SBP":     ("Systolic BP", "mmHg",   80.0, 220.0),
    "DBP":     ("Diastolic BP","mmHg",   40.0, 140.0),
    "ACT_MIN": ("Activity Minutes (wk)","min",0.0, 10000.0),
}

def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

def normalized_change(baseline: float | None, current: float | None, higher_is_better: bool) -> float:
    if baseline is None or baseline <= 0 or current is None:
        return 0.0
    raw = (current - baseline) / baseline if higher_is_better else (baseline - current) / baseline
    return clamp(raw, -1.0, 1.0)

def sentinel_score(baseline: dict, current: dict) -> float:
    used = []
    weight_sum = 0.0
    for k, w in WEIGHTS.items():
        b = baseline.get(k)
        c = current.get(k)
        n = normalized_change(b, c, HIGHER_IS_BETTER[k])
        if b is not None and c is not None:
            used.append((w, n))
            weight_sum += w
    if weight_sum == 0.0:
        return 50.0  # neutral when nothing to compare
    weighted_delta = 100.0 * sum((w / weight_sum) * n for (w, n) in used)
    return clamp(50.0 + weighted_delta, 0.0, 100.0)

# ---- Load/save helpers ----
def load_history() -> pd.DataFrame:
    try:
        df = pd.read_csv(HISTORY_CSV, parse_dates=["date"])
        df = df.sort_values("date")
        return df
    except Exception:
        return pd.DataFrame({"date": pd.to_datetime([], utc=False), "score": []})

def save_score(the_date: date, score: float):
    df = load_history()
    dts = pd.to_datetime([the_date])
    new_row = pd.DataFrame({"date": dts, "score": [float(score)]})
    # Drop any existing row for same date, then append
    if not df.empty:
        df = df[df["date"].dt.date != the_date]
    df = pd.concat([df, new_row], ignore_index=True).sort_values("date")
    # Keep last 30 days
    if not df.empty:
        cutoff = df["date"].max() - pd.Timedelta(days=30)
        df = df[df["date"] >= cutoff]
    df.to_csv(HISTORY_CSV, index=False)

def load_baseline() -> dict:
    try:
        with open(BASELINE_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"VO2_MAX":35, "RHR":72, "HRV":40, "SBP":130, "DBP":85, "ACT_MIN":150}

def save_baseline(baseline: dict):
    with open(BASELINE_JSON, "w", encoding="utf-8") as f:
        json.dump(baseline, f)

# ---- Sidebar: Baseline setup ----
st.sidebar.header("Baseline setup")
baseline_vals = load_baseline()
baseline = {}
for k, (label, unit, lo, hi) in LABELS.items():
    baseline[k] = st.sidebar.number_input(
        f"{label} ({unit})",
        min_value=float(lo), max_value=float(hi),
        value=float(baseline_vals.get(k, np.nan) if baseline_vals.get(k) is not None else lo),
        step=1.0, key=f"base_{k}"
    )

if st.sidebar.button("Save baseline"):
    save_baseline(baseline)
    st.sidebar.success("Baseline saved.")

st.sidebar.caption("Tip: Baseline is your personal starting point. You can update it any time.")

# ---- Main UI ----
st.title("Bumblebeat Sentinel — Non-Acoustic")
st.caption("Personal heart‑wellness trend from everyday metrics. **Not a medical device. For general wellness only.**")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Today's inputs")
    current = {}
    for k, (label, unit, lo, hi) in LABELS.items():
        current[k] = st.number_input(
            f"{label} ({unit})",
            min_value=float(lo), max_value=float(hi),
            value=float(baseline[k]), step=1.0, key=f"cur_{k}"
        )

    today = st.date_input("Entry date", value=date.today())
    todays_score = sentinel_score(baseline, current)
    st.metric("Today's Sentinel Score (0–100)", f"{todays_score:.1f}")
    if st.button("Save today's score"):
        save_score(today, todays_score)
        st.success(f"Saved {todays_score:.1f} for {today.isoformat()}")

with col2:
    st.subheader("History (last 30 days)")
    df = load_history()
    if df.empty:
        st.write("No entries yet. Save today's score to start tracking.")
    else:
        st.dataframe(df.assign(date=df["date"].dt.date).sort_values("date", ascending=False), use_container_width=True)

st.subheader("30‑day trajectory")
df = load_history()
fig, ax = plt.subplots(figsize=(7, 3.5))  # single chart, no specific colors
if df.empty:
    ax.text(0.5, 0.5, "No data yet", ha="center", va="center", transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])
else:
    ax.plot(df["date"], df["score"], marker="o")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score (0–100)")
    ax.set_xlabel("Date")
    fig.autofmt_xdate()

st.pyplot(fig)

st.caption("How it works: Higher is better for VO₂ Max, HRV, and activity minutes; lower is better for resting HR and blood pressure. The score is centered at 50 and clamped to 0–100.")
