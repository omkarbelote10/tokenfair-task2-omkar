#!/usr/bin/env python3
"""Parse raw benchmark logs in logs/ and regenerate results/results.csv and charts."""
import csv
import json
import os
import re
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(ROOT, "logs")
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)


def load_json(name):
    with open(os.path.join(LOGS, name), encoding="utf-8") as f:
        return json.load(f)


def parse_load_ms(name):
    text = open(os.path.join(LOGS, name), encoding="utf-8", errors="replace").read()
    m = re.search(r"load time\s*=\s*([\d.]+)\s*ms", text)
    return float(m.group(1)) if m else None


def parse_ram():
    text = open(os.path.join(LOGS, "peak_ram.txt"), encoding="utf-8").read()
    out = {}
    for line in text.splitlines():
        m = re.search(r"(\S+)\s*\|\s*VmHWM:\s*(\d+)\s*kB", line)
        if m:
            out[m.group(1)] = int(m.group(2)) / 1024.0
    return out


def main():
    q4_b = {(r["n_threads"], "pp" if r["n_prompt"] > 0 else "tg"): r for r in load_json("q4_bench.json")}
    q8_b = {(r["n_threads"], "pp" if r["n_prompt"] > 0 else "tg"): r for r in load_json("q8_bench.json")}
    q4_t = {r["n_prompt"]: r for r in load_json("q4_ttft.json")}
    q8_t = {r["n_prompt"]: r for r in load_json("q8_ttft.json")}
    ram = parse_ram()

    loads = {
        "Q4_K_M": (parse_load_ms("step4_q4_cold.txt"), parse_load_ms("step4_q4_warm.txt")),
        "Q8_0":   (parse_load_ms("step4_q8_cold.txt"), parse_load_ms("step4_q8_warm.txt")),
    }

    rows = []
    for model, b, t_map, r_key, fsize in [
        ("Q4_K_M", q4_b, q4_t, "Q4_K_M_p128_n128_t4", 462.96),
        ("Q8_0",   q8_b, q8_t, "Q8_0_p128_n128_t4",   638.74),
    ]:
        for t in [1, 2, 4, 6]:
            pp, tg = b[(t, "pp")], b[(t, "tg")]
            rows.append({
                "device": "Xiaomi 14 Civi (24053PY09I, SM8635)",
                "llama_cpp_commit": pp["build_commit"],
                "model": model,
                "file_size_mib": fsize,
                "threads": t,
                "pp128_mean_tps": round(pp["avg_ts"], 2),
                "pp128_min_tps": round(min(pp["samples_ts"]), 2),
                "pp128_max_tps": round(max(pp["samples_ts"]), 2),
                "pp128_std_tps": round(pp["stddev_ts"], 2),
                "tg128_mean_tps": round(tg["avg_ts"], 2),
                "tg128_min_tps": round(min(tg["samples_ts"]), 2),
                "tg128_max_tps": round(max(tg["samples_ts"]), 2),
                "tg128_std_tps": round(tg["stddev_ts"], 2),
                "ttft_20_s": round(20 / t_map[20]["avg_ts"], 3) if t == 4 else "",
                "ttft_100_s": round(100 / t_map[100]["avg_ts"], 3) if t == 4 else "",
                "ttft_300_s": round(300 / t_map[300]["avg_ts"], 3) if t == 4 else "",
                "peak_ram_mib": round(ram[r_key], 2) if t == 4 else "",
                "load_cold_ms": loads[model][0] if t == 4 else "",
                "load_warm_ms": loads[model][1] if t == 4 else "",
            })

    with open(os.path.join(OUT, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Chart 1: decode_by_threads.png
    threads = [1, 2, 4, 6]
    x = np.array(threads, dtype=float)
    q4_tg = [q4_b[(t, "tg")]["avg_ts"] for t in threads]
    q4_err = [
        [q4_b[(t, "tg")]["avg_ts"] - min(q4_b[(t, "tg")]["samples_ts"]) for t in threads],
        [max(q4_b[(t, "tg")]["samples_ts"]) - q4_b[(t, "tg")]["avg_ts"] for t in threads],
    ]
    q8_tg = [q8_b[(t, "tg")]["avg_ts"] for t in threads]
    q8_err = [
        [q8_b[(t, "tg")]["avg_ts"] - min(q8_b[(t, "tg")]["samples_ts"]) for t in threads],
        [max(q8_b[(t, "tg")]["samples_ts"]) - q8_b[(t, "tg")]["avg_ts"] for t in threads],
    ]

    fig, ax = plt.subplots(figsize=(8.4, 5.1), dpi=200)
    ax.set_facecolor("#FAFAFA")
    ax.errorbar(x - 0.07, q4_tg, yerr=q4_err, fmt="-o", color="#1F77B4", linewidth=2.3,
                markersize=7.5, capsize=5, label="Q4_K_M (463 MiB) — mean & min–max")
    ax.errorbar(x + 0.07, q8_tg, yerr=q8_err, fmt="-s", color="#D95F02", linewidth=2.3,
                markersize=7.5, capsize=5, label="Q8_0 (639 MiB) — mean & min–max")
    ax.axhline(10.0, color="#2E7D32", linestyle="--", linewidth=1.6, label="TokenFair target (≥ 10 tok/s)")

    for i, (o4, o8) in enumerate(zip([(-36, -3), (-36, -3), (-38, 6), (-38, 3)],
                                     [(10, 4), (10, 4), (10, -14), (10, -12)])):
        ax.annotate(f"{q4_tg[i]:.1f}", (x[i] - 0.07, q4_tg[i]), textcoords="offset points",
                    xytext=o4, fontsize=9.5, fontweight="bold", color="#1F77B4")
        ax.annotate(f"{q8_tg[i]:.1f}", (x[i] + 0.07, q8_tg[i]), textcoords="offset points",
                    xytext=o8, fontsize=9.5, fontweight="bold", color="#D95F02")

    ax.set_title("Qwen2.5-0.5B Decode Speed (tg128) vs CPU Threads\nXiaomi 14 Civi (Snapdragon 8s Gen 3 / SM8635) | llama.cpp de66854",
                 fontsize=11.5, fontweight="bold", pad=12)
    ax.set_xlabel("CPU Threads (-t)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Decode Speed (tokens / second)", fontsize=11, fontweight="bold")
    ax.set_xticks(threads)
    ax.set_xlim(0.3, 6.75)
    ax.set_ylim(0, 74)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "decode_by_threads.png"), dpi=200)
    plt.close(fig)

    # Chart 2: peak_ram.png
    labels = ["Q4_K_M\n(p128, n128, t=4)", "Q4_K_M\n(p512, n128, t=4)", "Q8_0\n(p128, n128, t=4)"]
    f_sizes = [462.96, 462.96, 638.74]
    p_rams = [ram["Q4_K_M_p128_n128_t4"], ram["Q4_K_M_p512_n128_tBest"], ram["Q8_0_p128_n128_t4"]]
    ovh = [p - f for p, f in zip(p_rams, f_sizes)]

    fig, ax = plt.subplots(figsize=(8.2, 5.1), dpi=200)
    ax.set_facecolor("#FAFAFA")
    ix = np.arange(len(labels))
    ax.bar(ix, f_sizes, 0.45, label="Model file size on disk (MiB)", color="#336699", edgecolor="white")
    ax.bar(ix, ovh, 0.45, bottom=f_sizes, label="Runtime overhead (repacked weights, KV cache, buffers)",
           color="#88BBD6", edgecolor="white")
    ax.axhline(1024.0, color="#C62828", linestyle="--", linewidth=1.8, label="TokenFair Peak RAM limit (1,024 MiB / 1 GB)")

    for i, (fs, pr, ov) in enumerate(zip(f_sizes, p_rams, ovh)):
        status = "PASS" if pr < 1024 else "FAIL (+183 MiB)"
        col = "#1B5E20" if pr < 1024 else "#B71C1C"
        ax.text(ix[i], pr + 24, f"{pr:.1f} MiB\n({status})", ha="center", va="bottom",
                fontsize=9.5, fontweight="bold", color=col)
        ax.text(ix[i], fs / 2, f"{fs:.0f} MiB\nfile", ha="center", va="center",
                fontsize=8.8, fontweight="bold", color="white")
        ax.text(ix[i], fs + ov / 2, f"+{ov:.0f} MiB\noverhead", ha="center", va="center",
                fontsize=8.3, fontweight="bold", color="#1A3A52")

    ax.set_title("Peak Memory Usage (VmHWM) vs Model Size — Qwen2.5-0.5B\nXiaomi 14 Civi (SM8635, 8 GB RAM) | llama.cpp de66854",
                 fontsize=11.5, fontweight="bold", pad=12)
    ax.set_ylabel("Memory (MiB)", fontsize=11, fontweight="bold")
    ax.set_xticks(ix)
    ax.set_xticklabels(labels, fontsize=10, fontweight="bold")
    ax.set_ylim(0, 1460)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.8)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "peak_ram.png"), dpi=200)
    plt.close(fig)

    print("Regenerated results.csv, decode_by_threads.png, peak_ram.png")


if __name__ == "__main__":
    main()
