"""Streamlit dashboard for Windows Performance & Battery Telemetry Analyzer."""
from pathlib import Path
import subprocess
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psutil
import streamlit as st

from analyzer import detect_anomalies, detect_memory_leak, load, summarize
from battery_report import generate_report, parse_capacity
from collector import collect

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
REPORT_DIR = ROOT / "reports"
DATA_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)
DEFAULT_CSV = ROOT / "before.csv"
LIVE_CSV = DATA_DIR / "live_telemetry.csv"

st.set_page_config(page_title="Windows Telemetry Analyzer", page_icon="📊", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 14px 16px; border-radius: 12px;}
.small-muted {color: #8b949e; font-size: .9rem;}
</style>
""", unsafe_allow_html=True)

st.title("🖥️ Windows Performance & Battery Telemetry Analyzer")
st.caption("Monitor system resources, inspect historical telemetry, detect anomalies, and review battery health.")

with st.sidebar:
    st.header("Controls")
    source_options = {}
    if DEFAULT_CSV.exists():
        source_options["Existing run (before.csv)"] = DEFAULT_CSV
    if LIVE_CSV.exists():
        source_options["Latest live collection"] = LIVE_CSV
    selected_label = st.selectbox("Telemetry dataset", list(source_options) or ["No CSV found"])
    st.divider()
    st.subheader("Collect new telemetry")
    duration = st.select_slider("Collection duration", options=[10, 30, 60, 120, 300], value=30, format_func=lambda x: f"{x} seconds")
    interval = st.selectbox("Sampling interval", [1, 2, 5], index=1, format_func=lambda x: f"Every {x} second(s)")
    run_collection = st.button("▶ Collect telemetry", use_container_width=True, type="primary")
    st.caption("Collection runs on this Windows computer and may take the selected duration.")
    st.divider()
    st.caption("Project: Python · Streamlit · Pandas · Plotly · psutil")

if run_collection:
    try:
        if LIVE_CSV.exists():
            LIVE_CSV.unlink()
        progress = st.progress(0, text="Collecting system telemetry…")
        collect(str(LIVE_CSV), int(duration), int(interval))
        progress.progress(100, text="Collection complete")
        st.success(f"Saved telemetry to {LIVE_CSV.relative_to(ROOT)}. Select it in the sidebar to inspect it.")
        st.rerun()
    except Exception as exc:
        st.error(f"Telemetry collection failed: {exc}")

# Live machine snapshot
cpu_now = psutil.cpu_percent(interval=0.4)
mem = psutil.virtual_memory()
disk = psutil.disk_usage(str(ROOT.anchor or "/"))
battery = psutil.sensors_battery()

m1, m2, m3, m4 = st.columns(4)
m1.metric("CPU usage", f"{cpu_now:.1f}%")
m2.metric("Memory usage", f"{mem.percent:.1f}%", f"{mem.used / (1024**3):.1f} GB used")
m3.metric("Disk usage", f"{disk.percent:.1f}%", f"{disk.free / (1024**3):.1f} GB free")
m4.metric("Battery", f"{battery.percent:.0f}%" if battery else "Unavailable", "Charging" if battery and battery.power_plugged else ("On battery" if battery else "No battery detected"))

left, right = st.columns([1.5, 1])
with left:
    st.subheader("Telemetry analysis")
    if selected_label == "No CSV found" or selected_label not in source_options:
        st.info("No telemetry CSV is available yet. Use the sidebar to collect data, or place before.csv in the project folder.")
        df = None
    else:
        csv_path = source_options[selected_label]
        try:
            df = load(str(csv_path))
            if df.empty:
                st.warning("The selected CSV contains no samples.")
                df = None
        except Exception as exc:
            st.error(f"Could not read {csv_path.name}: {exc}")
            df = None

    if df is not None:
        analyzed = detect_anomalies(df)
        summary = summarize(df)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Samples", f"{summary['samples']:,}")
        c2.metric("Average CPU", f"{summary['avg_cpu']:.2f}%")
        c3.metric("Peak CPU", f"{summary['max_cpu']:.2f}%")
        c4.metric("Average memory", f"{summary['avg_mem']:.2f}%")

        metric = st.selectbox("Chart metric", ["CPU", "Memory", "Disk", "Battery"], index=0)
        col_map = {"CPU": "cpu_percent", "Memory": "mem_percent", "Disk": "disk_percent", "Battery": "battery_percent"}
        col = col_map[metric]
        if col in analyzed.columns and analyzed[col].notna().any():
            chart_df = analyzed.dropna(subset=[col]).copy()
            fig = px.line(chart_df, x="timestamp", y=col, title=f"{metric} utilization over time", markers=True)
            fig.update_layout(height=370, margin=dict(l=10, r=10, t=55, b=10), yaxis_title="Percent (%)", xaxis_title="Time", hovermode="x unified")
            if metric == "CPU":
                spikes = chart_df[chart_df["is_anomaly"]]
                if not spikes.empty:
                    fig.add_scatter(x=spikes["timestamp"], y=spikes[col], mode="markers", name="Anomaly", marker=dict(color="#ef4444", size=10, symbol="x"))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(f"No {metric.lower()} readings are available in this CSV.")

        anomalies = analyzed[analyzed["is_anomaly"]]
        a1, a2 = st.columns(2)
        a1.metric("CPU anomalies", int(len(anomalies)))
        leak = detect_memory_leak(analyzed)
        a2.metric("Possible memory leak", "Detected" if leak else "Not detected")
        with st.expander("View telemetry records"):
            st.dataframe(analyzed, use_container_width=True, hide_index=True)
        st.download_button("⬇ Download selected CSV", data=csv_path.read_bytes(), file_name=csv_path.name, mime="text/csv")

with right:
    st.subheader("Battery health")
    if battery:
        st.progress(int(battery.percent), text=f"Current charge: {battery.percent:.0f}%")
        st.write("**Power status:**", "Plugged in" if battery.power_plugged else "Discharging")
        if battery.secsleft not in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN) and battery.secsleft >= 0:
            mins = battery.secsleft // 60
            st.write(f"**Estimated remaining:** {mins // 60}h {mins % 60}m")
    else:
        st.info("Windows did not report a battery. Battery details may be unavailable on desktops or unsupported devices.")

    if st.button("Generate Windows battery report", use_container_width=True):
        try:
            html_path = REPORT_DIR / "battery-report.html"
            generate_report(str(html_path))
            html = html_path.read_text(encoding="utf-8", errors="ignore")
            capacity = parse_capacity(html)
            st.session_state["battery_capacity"] = capacity
            st.session_state["battery_html"] = html
            st.session_state["battery_report_path"] = html_path
            st.success("Battery report generated.")
        except (OSError, subprocess.SubprocessError, FileNotFoundError) as exc:
            st.error(f"Could not generate battery report. This feature requires Windows powercfg. Details: {exc}")

    capacity = st.session_state.get("battery_capacity")
    if capacity:
        st.metric("Battery health (capacity-based)", f"{capacity['health_pct']}%" if capacity["health_pct"] is not None else "Unavailable")
        st.write(f"Design capacity: {capacity['design_mwh']:,} mWh" if capacity['design_mwh'] else "Design capacity: unavailable")
        st.write(f"Full-charge capacity: {capacity['full_charge_mwh']:,} mWh" if capacity['full_charge_mwh'] else "Full-charge capacity: unavailable")
        report_path = st.session_state.get("battery_report_path")
        if report_path and report_path.exists():
            st.download_button("⬇ Download battery HTML report", data=report_path.read_bytes(), file_name="battery-report.html", mime="text/html")
    else:
        st.caption("Generate a Windows battery report to compare design and full-charge capacity.")

st.divider()
st.subheader("Top processes by CPU")
process_rows = []
for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
    try:
        info = proc.info
        process_rows.append({"PID": info["pid"], "Process": info["name"] or "Unknown", "CPU %": info["cpu_percent"] or 0.0, "Memory %": info["memory_percent"] or 0.0})
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        continue
if process_rows:
    proc_df = pd.DataFrame(process_rows).sort_values("CPU %", ascending=False).head(10)
    st.dataframe(proc_df, use_container_width=True, hide_index=True)
else:
    st.info("Process details are unavailable.")

st.caption("Note: CPU, memory, disk and battery cards show a current snapshot when the page loads. Historical charts use the selected CSV. Battery health is estimated from full-charge capacity divided by design capacity; it is not a complete battery diagnostic.")
