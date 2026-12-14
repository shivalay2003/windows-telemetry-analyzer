# Windows Performance & Battery Telemetry Analyzer

A Windows-focused Python project that collects system telemetry, detects CPU anomalies, checks memory trends, parses Windows battery capacity reports, compares before/after runs, and provides an interactive Streamlit dashboard.

## Features

- Collect timestamped CPU, memory, disk, battery, and top-process data into CSV.
- Detect unusually high CPU readings using a rolling z-score.
- Flag sustained memory growth as a possible memory leak indicator.
- Generate CPU and memory charts with Matplotlib.
- Generate and parse the Windows `powercfg /batteryreport` HTML report.
- Compare two telemetry CSV files to quantify CPU and memory changes.
- Explore historical data, interactive Plotly charts, current system snapshots, top processes, and downloadable reports in a Streamlit dashboard.

## Requirements

- Windows 10/11
- Python 3.10 or newer (the original project was tested with Python 3.13.5)

## Setup

Open Command Prompt in this project folder and run:

```bash
python -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Launch the dashboard

```bash
streamlit run app.py
```

Streamlit will print a local URL (usually `http://localhost:8501`) and may open it in your browser.

## Collect telemetry from the command line

Collect five minutes of samples at the default two-second interval:

```bash
python collector.py --duration 300 --interval 2 --out before.csv
```

Generate a static CPU/memory report:

```bash
python report.py --csv before.csv --out reports/before.png
```

Generate a Windows battery report and parse its capacity figures:

```bash
python -c "import battery_report as b; p=b.generate_report('reports/battery-report.html'); print(b.parse_capacity(open(p, encoding='utf-8', errors='ignore').read()))"
```

## Compare before and after

1. Collect a baseline: `python collector.py --duration 300 --out before.csv`
2. Make one change (for example, close an application).
3. Collect again: `python collector.py --duration 300 --out after.csv`
4. Compare: `python compare.py before.csv after.csv`

Negative CPU or memory percentage change indicates a lower average in the second run. For a fair comparison, keep the collection duration, sampling interval, power state, and workload as similar as possible.

## Run tests

```bash
python -m pytest -v
```

## Project structure

```text
windows-telemetry-analyzer/
├── app.py                  # Streamlit dashboard
├── analyzer.py             # Analysis, anomaly detection, summaries, comparisons
├── collector.py            # Windows system telemetry collection
├── battery_report.py       # Windows battery report generation and parsing
├── report.py               # Static Matplotlib report
├── compare.py              # CLI before/after comparison
├── tests/                  # Automated tests
├── data/                   # Dashboard-collected telemetry (created at runtime)
├── reports/                # Generated reports (created at runtime)
├── requirements.txt
└── README.md
```

## Notes and limitations

- Battery reporting uses Windows `powercfg`; it is not supported on non-Windows systems.
- Battery health is a capacity-based estimate: full-charge capacity divided by design capacity. It is not a complete battery diagnostic.
- Live metric cards are snapshots taken when the dashboard page loads. Historical charts are based on the selected CSV file.
- Process visibility can vary depending on Windows permissions.
- An anomaly is a statistical signal, not proof of a hardware or software fault.

## Suggested portfolio evidence

Add screenshots of the dashboard, a sample performance chart, and a redacted battery report. In the README results section, include measured before/after values from your own comparable runs; do not claim performance improvements without collecting both datasets.

## License

Choose a license before publishing this repository (for example, MIT if you want to permit reuse).
