"""
PROMETHEUS — Synthetic Dashboard Image Generator

Creates a fake Grafana-style monitoring dashboard with a clear CPU spike
so you can test the Gemini Vision pipeline without needing a real screenshot.

Output: data/test_images/sample_dashboard.png

Usage:
    python scripts/make_dashboard_image.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import matplotlib
matplotlib.use("Agg")  # no display needed
import matplotlib.pyplot as plt
import numpy as np

from config.settings import DATA_DIR


OUTPUT = DATA_DIR / "test_images" / "sample_dashboard.png"


def make_dashboard():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # Synthetic time-series data
    times = np.linspace(0, 60, 240)  # 60 mins, 15s buckets
    labels = ["14:00", "14:15", "14:30", "14:45", "15:00"]

    # CPU usage — normal baseline with a clear spike around minute 32
    rng = np.random.default_rng(42)
    cpu = 20 + 6 * rng.normal(size=len(times)).cumsum() / 30
    cpu = np.clip(cpu, 10, 35)
    spike_mask = (times > 32) & (times < 38)
    cpu[spike_mask] = np.linspace(40, 94, spike_mask.sum())
    cpu[(times >= 38) & (times < 45)] = 94 - np.linspace(0, 35, ((times >= 38) & (times < 45)).sum())

    # Request latency — also spikes
    latency = 80 + 15 * rng.normal(size=len(times)).cumsum() / 50
    latency = np.clip(latency, 50, 120)
    lat_spike = (times > 32) & (times < 40)
    latency[lat_spike] = np.linspace(180, 1200, lat_spike.sum())

    # Error rate
    errors = np.zeros(len(times))
    err_spike = (times > 33) & (times < 42)
    errors[err_spike] = np.linspace(2, 48, err_spike.sum())

    # Dark theme — make it look like Grafana
    plt.style.use("dark_background")
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    fig.patch.set_facecolor("#1f1f2e")
    fig.suptitle("payment-service · Production Monitoring",
                 fontsize=16, color="white", y=0.97)

    # CPU panel
    ax1 = axes[0]
    ax1.plot(times, cpu, color="#f48a37", linewidth=1.8)
    ax1.fill_between(times, 0, cpu, color="#f48a37", alpha=0.15)
    ax1.axhline(y=80, color="#ff5555", linestyle="--", linewidth=1, alpha=0.7,
                label="threshold 80%")
    ax1.set_ylabel("CPU %", color="white")
    ax1.set_title("CPU Usage  ·  current: 94%  ·  THRESHOLD BREACHED at 14:32",
                  loc="left", color="#ff8a4a", fontsize=11)
    ax1.set_ylim(0, 100)
    ax1.legend(loc="upper left", facecolor="#2a2a3a", edgecolor="none")

    # Latency panel
    ax2 = axes[1]
    ax2.plot(times, latency, color="#5dbcf5", linewidth=1.8)
    ax2.fill_between(times, 0, latency, color="#5dbcf5", alpha=0.15)
    ax2.axhline(y=500, color="#ff5555", linestyle="--", linewidth=1, alpha=0.7,
                label="threshold 500ms")
    ax2.set_ylabel("p99 latency (ms)", color="white")
    ax2.set_title("Request Latency p99  ·  current: 1.2s",
                  loc="left", color="#5dbcf5", fontsize=11)
    ax2.set_ylim(0, 1400)
    ax2.legend(loc="upper left", facecolor="#2a2a3a", edgecolor="none")

    # Errors panel
    ax3 = axes[2]
    ax3.plot(times, errors, color="#ff5555", linewidth=1.8)
    ax3.fill_between(times, 0, errors, color="#ff5555", alpha=0.2)
    ax3.set_ylabel("5xx err/sec", color="white")
    ax3.set_title("Error Rate  ·  current: 48/s  ·  spike began 14:33",
                  loc="left", color="#ff5555", fontsize=11)
    ax3.set_xlabel("Time", color="white")
    ax3.set_ylim(0, 55)

    # Make ticks show clock time
    for ax in axes:
        ax.set_facecolor("#1f1f2e")
        ax.grid(True, alpha=0.2)
        ax.tick_params(colors="#aaaaaa")
        for spine in ax.spines.values():
            spine.set_color("#444455")
    axes[-1].set_xticks([0, 15, 30, 45, 60])
    axes[-1].set_xticklabels(labels[:5])

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(OUTPUT, dpi=110, facecolor="#1f1f2e", bbox_inches="tight")
    plt.close()
    print(f"Saved dashboard: {OUTPUT}")
    return OUTPUT


if __name__ == "__main__":
    path = make_dashboard()
    print(f"\nTry the vision pipeline:")
    print(f"  python scripts/test_vision.py {path}")
