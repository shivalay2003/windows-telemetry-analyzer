"""Plot telemetry and print an anomaly summary."""
import argparse

import matplotlib.pyplot as plt

from analyzer import detect_anomalies, detect_memory_leak, load, summarize


def main(path, out_png):
    df = detect_anomalies(load(path))
    print("Summary:", summarize(df))
    print("Anomalies found:", int(df["is_anomaly"].sum()))
    print("Possible memory leak:", detect_memory_leak(df))

    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(df["timestamp"], df["cpu_percent"], label="CPU %")
    spikes = df[df["is_anomaly"]]
    ax[0].scatter(spikes["timestamp"], spikes["cpu_percent"], color="red", label="Anomaly")
    ax[0].legend()
    ax[1].plot(df["timestamp"], df["mem_percent"], color="green", label="Memory %")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(out_png)
    print("Saved", out_png)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="telemetry.csv")
    ap.add_argument("--out", default="report.png")
    a = ap.parse_args()
    main(a.csv, a.out)
