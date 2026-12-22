# TokenFair — Task 2: On-Device Phone Benchmark

**Student:** Omkar Belote (NITK Surathkal — Sanganitra / ACM NITK)  
**Device:** Xiaomi 14 Civi (`24053PY09I`, Qualcomm Snapdragon 8s Gen 3 / `SM8635`, 8 GB RAM, Android 16)  
**Model:** `Qwen2.5-0.5B-Instruct` (`Q4_K_M` and `Q8_0`)  
**Engine:** `llama.cpp` commit `de66854`

## Repository Structure

```text
tokenfair-task2-omkar/
├── README.md                    # Setup, reproducibility, AI disclosure, time spent
├── commands.md                  # Exact ordered commands run on Termux
├── REPORT.md                    # Full benchmark report, tables, charts, and analysis
├── learning-log.md              # Daily progress and concept notes
├── scripts/
│   ├── run_all.sh               # Stretch Goal E: automated benchmark runner (Steps 4–9)
│   └── generate_results.py      # Stretch Goal E: log parser -> CSV & Matplotlib charts
├── logs/                        # Raw terminal & JSON outputs for every reported number
├── results/
│   ├── results.csv              # Structured summary table (one row per configuration)
│   ├── decode_by_threads.png    # Decode speed (tg128) vs CPU threads for Q4_K_M & Q8_0
│   └── peak_ram.png             # Peak RSS (VmHWM) vs model file size and 1 GB limit
└── media/
    ├── screenshots/             # Termux build, first generation, and benchmark screenshots
    └── demo.mp4                 # <2 min screen recording (add before final submission)
```

## How to Reproduce

1. Install **Termux from F-Droid** (not Google Play) on a 64-bit ARM Android phone (≥4 GB RAM, ≥3 GB free storage).
2. Acquire the Termux wakelock from the notification drawer, disable battery saver, close background apps, and ensure battery > 50%.
3. Follow the build and download commands in [`commands.md`](commands.md) (built against `llama.cpp` commit `de66854`).
4. Run the automated benchmark suite (Stretch Goal E):
   ```bash
   chmod +x scripts/run_all.sh
   ./scripts/run_all.sh
   ```
5. Regenerate `results/results.csv` and both charts from raw logs:
   ```bash
   python3 scripts/generate_results.py
   ```

## Highlights & Stretch Goal Completed

- **Stretch Goal E (Automation):** Built `scripts/run_all.sh` to run Steps 4–9 with enforced cooldown timers, JSON+Markdown logging, automatic best-thread detection, and `/proc/$PID/status` `VmHWM` polling at 100 ms intervals, plus `scripts/generate_results.py` to parse raw logs into `results.csv` and both charts.
- **Additional regional language:** Tested **Marathi** alongside **Hindi** and **English** in Step 8, uncovering both 5× token inflation and UTF-8 byte-split truncation on Devanagari output.

## AI-Use Disclosure

Per the ground rules, AI assistance (Google Gemini) was used for:
1. Troubleshooting 2026 `llama.cpp` Android/Termux build flags (`-DLLAMA_CURL=OFF -DBUILD_SHARED_LIBS=OFF`, building targeted binaries `llama-cli`, `llama-bench`, `llama-completion`).
2. Drafting the bash automation script (`scripts/run_all.sh`) and Python parsing/plotting script (`scripts/generate_results.py`).
3. Reviewing calculations, structuring `REPORT.md`, and checking explanations of hardware behaviors (e.g., ARM `MATMUL_INT8`/`DOTPROD` prefill speedups on `Q8_0` and `REPACK` memory overhead).

All measurements, raw logs, screenshots, and screen recordings were executed directly on my own Xiaomi 14 Civi phone, and every command and result was verified manually.


## Screenshots

![Device Info Screenshot](media/screenshots/01_device_info.png)
![Live Generation Screenshot](media/screenshots/02_live_generation.png)
![Ram Benchmark Screenshot](media/screenshots/03_benchmark_ram.png)

## Video Link

[![Click Here]](https://drive.google.com/drive/folders/1XPg2DoU95mjPuP1krZ_hsc6Etv6An00A?usp=sharing)

