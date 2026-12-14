"""Detect anomalies in telemetry and compare before/after runs."""
import pandas as pd


def load(path):
    df = pd.read_csv(path, parse_dates=["timestamp"])
    return df.sort_values("timestamp").reset_index(drop=True)


def detect_anomalies(df, column="cpu_percent", window=10, z_thresh=3.0):
    """Flag rows where a metric is more than z_thresh std devs above the mean of the previous `window` samples."""
    rolling_mean = df[column].shift(1).rolling(window, min_periods=3).mean()
    rolling_std = df[column].shift(1).rolling(window, min_periods=3).std()
    z = (df[column] - rolling_mean) / rolling_std.replace(0, float("nan"))
    out = df.copy()
    out["z_score"] = z
    out["is_anomaly"] = z > z_thresh
    return out


def detect_memory_leak(df, min_rise=5.0):
    """Return True if memory use rises steadily by at least min_rise percentage points."""
    if len(df) < 5:
        return False
    first = df["mem_percent"].iloc[: len(df) // 4].mean()
    last = df["mem_percent"].iloc[-(len(df) // 4):].mean()
    return (last - first) >= min_rise


def summarize(df):
    return {
        "samples": len(df),
        "avg_cpu": float(round(df["cpu_percent"].mean(), 2)),
        "max_cpu": float(round(df["cpu_percent"].max(), 2)),
        "avg_mem": float(round(df["mem_percent"].mean(), 2)),
        "top_cpu_process": df["top_process"].mode().iloc[0] if len(df) else None,
    }


def compare(before, after):
    """Percent change in average CPU/memory between two runs (negative = improvement)."""
    b, a = summarize(before), summarize(after)
    return {
        "cpu_change_pct": round((a["avg_cpu"] - b["avg_cpu"]) / b["avg_cpu"] * 100, 2)
        if b["avg_cpu"] else None,
        "mem_change_pct": round((a["avg_mem"] - b["avg_mem"]) / b["avg_mem"] * 100, 2)
        if b["avg_mem"] else None,
    }
