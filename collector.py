"""Collect system telemetry (CPU, memory, disk, top process) into a CSV."""
import argparse
import csv
import os
import time
from datetime import datetime

import psutil

FIELDS = ["timestamp", "cpu_percent", "mem_percent", "disk_percent",
          "battery_percent", "top_process", "top_process_cpu"]


def sample():
    """Take one telemetry sample and return it as a dict."""
    procs = []
    for p in psutil.process_iter(["name", "cpu_percent"]):
        procs.append((p.info["cpu_percent"] or 0.0, p.info["name"] or "unknown"))
    top_cpu, top_name = max(procs) if procs else (0.0, "unknown")

    battery = psutil.sensors_battery()
    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "cpu_percent": psutil.cpu_percent(interval=None),
        "mem_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage(os.path.abspath(os.sep)).percent,
        "battery_percent": battery.percent if battery else "",
        "top_process": top_name,
        "top_process_cpu": top_cpu,
    }


def collect(out_file, duration_s, interval_s):
    new_file = not os.path.exists(out_file)
    psutil.cpu_percent(interval=None)  # prime the counter
    end = time.time() + duration_s
    with open(out_file, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        while time.time() < end:
            time.sleep(interval_s)
            row = sample()
            writer.writerow(row)
            f.flush()
            print(row)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="telemetry.csv")
    ap.add_argument("--duration", type=int, default=300, help="seconds")
    ap.add_argument("--interval", type=int, default=2, help="seconds")
    args = ap.parse_args()
    collect(args.out, args.duration, args.interval)
