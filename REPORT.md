# TokenFair Task 2: On-Device LLM Benchmark Report

**Author:** Omkar Belote (NITK Surathkal — Sanganitra / ACM NITK)  
**Date:** December 22, 2026  
**Target Model:** Qwen2.5-0.5B-Instruct (`Q4_K_M` and `Q8_0`, 630.17M stored parameters)  
**Inference Engine:** `llama.cpp` commit `de66854` (CPU backend: `NEON`, `ARM_FMA`, `FP16_VA`, `MATMUL_INT8`, `DOTPROD`, `OPENMP`, `REPACK`)

---

## 1. Device and Test Setup

All measurements were collected directly on a non-rooted Android smartphone running Termux (installed from F-Droid) with Termux wakelock active, background apps closed, and 2–2.5 minute cooldowns between heavy runs.

| Parameter | Value |
| :--- | :--- |
| **Phone Model** | Xiaomi 14 Civi (`24053PY09I`, Manufacturer: Xiaomi) |
| **Android Version** | Android 16 |
| **Chipset / SoC** | Qualcomm Snapdragon 8s Gen 3 (`SM8635` / `pineapple`, 8 cores: 1× Cortex-X4 + 4× Cortex-A720 + 3× Cortex-A520) |
| **Total RAM** | 8 GB physical (`7.1 GiB` usable by OS; `2.3 GiB` available before test; `8.0 GiB` zRAM/swap) |
| **Free Storage** | 77 GB free (of 227 GB on `/data/user/0`) |
| **Battery Level at Start** | `70 %` |
| **Power Saving Mode** | Off |
| **Charging During Benchmarks** | `No` |
| **Room Temperature Feel** | `Mild` |
| **`llama.cpp` Version** | `de66854` (`cmake -B build -DLLAMA_CURL=OFF -DBUILD_SHARED_LIBS=OFF`) |
| **Model File Sizes** | `qwen2.5-0.5b-instruct-q4_k_m.gguf`: **462.96 MiB** (`485,452,288` bytes, `469M` in `ls -lh`)<br>`qwen2.5-0.5b-instruct-q8_0.gguf`: **638.74 MiB** (`669,763,072` bytes, `645M` in `ls -lh`) |

### Step 4 Checkpoint: Reading the `llama-completion` Timing Summary

On the cold first generation (`logs/step4_q4_cold.txt`, 4 threads, `-n 64`, prompt: `"Write one polite sentence asking a teacher for more time."`), `llama.cpp` printed:

- **`load time = 1211.82 ms`**: Time spent opening the GGUF file from flash storage (`mmap`), parsing model metadata, allocating memory buffers, and repacking quantized tensors into ARM-friendly layouts before any inference starts.
- **`prompt eval time = 90.03 ms / 11 tokens (8.18 ms/tok, 122.18 tok/s)`**: The **prefill** phase—reading all 11 input prompt tokens in parallel to populate the KV cache and compute the first output token's logits. This directly determines warm Time to First Token (TTFT).
- **`eval time = 1093.91 ms / 63 runs (17.36 ms/tok, 57.59 tok/s)`**: The **decode** phase—generating the remaining 63 output tokens sequentially, one token per forward pass. This determines how fast rewritten text streams onto the user's keyboard.

---

## 2. Benchmark Results Summary

Every `llama-bench` test was repeated 3 times (`-r 3`). Values below report the **mean** followed by the **[min – max]** range from `logs/q4_bench.json`, `logs/q8_bench.json`, `logs/q4_ttft.json`, `logs/q8_ttft.json`, `logs/peak_ram.txt`, and `logs/step4_*.txt`.

### 2.1 Thread Sweep, TTFT, Peak RAM, and Load Time

| Model | Threads | `pp128` Mean [Min–Max] (tok/s) | `tg128` Mean [Min–Max] (tok/s) | TTFT 20 / 100 / 300 tok (s) | Peak RAM (`VmHWM`) | Cold / Warm Load (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Q4_K_M** | 1 | 39.88 [36.20 – 45.66] | 26.34 [21.12 – 34.11] | — | — | — |
| **Q4_K_M** | 2 | 81.72 [77.89 – 88.80] | 37.74 [31.89 – 40.84] | — | — | — |
| **Q4_K_M** | **4 (Best)** | 136.10 [135.20 – 137.23] | **52.52** [36.35 – 63.17] | **0.213 / 1.224 / 3.522** | **739.27 MiB** (`757,012 kB`) | **1211.8 / 568.1** |
| **Q4_K_M** | 6 | 146.63 [144.28 – 149.08] | 38.51 [31.84 – 47.75] | — | — | — |
| **Q8_0** | 1 | 144.81 [108.58 – 163.21] | 42.45 [30.48 – 48.98] | — | — | — |
| **Q8_0** | **2 (Best)** | 317.75 [317.62 – 317.86] | **50.19** [40.07 – 56.31] | — | — | — |
| **Q8_0** | 4 | 255.33 [192.74 – 309.60] | 43.73 [33.00 – 51.32] | **0.060 / 0.266 / 1.036** | **1207.21 MiB** (`1,236,188 kB`) | **1378.9 / 782.5** |
| **Q8_0** | 6 | 355.77 [197.20 – 612.90] | 32.59 [26.19 – 42.19] | — | — | — |

### 2.2 Step 6 Verification: TTFT Formula vs. Real Prompt & Cold vs. Warm Load

- **TTFT formula check (`TTFT = prompt_tokens / pp_speed`, 4 threads):**
  - On an **83-token** email-rewrite prompt (`logs/step6_verify_q4.txt` and `step6_verify_q8.txt`):
    - **Q4_K_M:** Predicted from `pp100 = 81.70 tok/s` is `83 / 81.70 = 1015.9 ms`; measured `prompt eval time` in `llama-completion` was **`891.13 ms`** (`93.14 tok/s`, within 12.3%, with the CLI run slightly faster due to favorable big-core scheduling).
    - **Q8_0:** Predicted from `pp100` median (`285.88 tok/s`; mean was skewed to `375.48 tok/s` by a single `603.3 tok/s` burst) is `83 / 285.88 = 290.3 ms`; measured `prompt eval time` was **`398.31 ms`** (`208.38 tok/s`), consistent with the observed `pp` variance on `Q8_0`.
- **Cold vs. Warm Model Load Time:**
  - **Q4_K_M:** Cold load = **1211.82 ms** vs. Warm repeat = **568.07 ms** (**2.13× slower cold**).
  - **Q8_0:** Cold load = **1378.85 ms** vs. Warm repeat = **782.45 ms** (**1.76× slower cold**).
  - **Why:** On the first run, the OS must read the 463–639 MiB GGUF file from flash storage (UFS) into memory. On an immediate repeat run, those file pages are already hot in the Linux page cache, so `mmap` faults are served straight from RAM; the remaining ~0.57–0.78 s is CPU-side GGUF parsing, memory allocation, and ARM tensor repacking (`REPACK = 1`).
- **KV Cache / Context Growth Check (`p128` vs. `p512`):**
  - `Q4_K_M` peak RAM at `p128, n128, t=4` was **739.25 MiB** (`756,992 kB`) vs. **739.10 MiB** (`756,836 kB`) at `p512, n128, t=4` (effectively 0 MiB delta). This happens because `llama-bench` pre-allocates its context/batch scratch buffers up front, and Qwen2.5-0.5B uses Grouped-Query Attention (only 2 KV heads × 64 head dim × 24 layers × 2 tensors × 2 bytes FP16 = **12 KiB/token**, or just **~6 MiB** for 512 tokens), which fits inside the pre-allocated arena.

---

## 3. Charts

![Decode Speed vs CPU Threads](results/decode_by_threads.png)

![Peak RAM Comparison](results/peak_ram.png)

---

## 4. English vs. Regional Languages (Link to Task 1)

Using a parallel FLORES-style sentence wrapped in the identical prefix `"Rewrite politely: "` with `Q4_K_M` at 4 threads and `-n 16` (`logs/step8_lang_compare.txt`):

| Language | Prompt Tokens | Token Ratio vs. EN | Prompt Eval Time (ms) | Warm TTFT (s) | TTFT Ratio vs. EN |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **English** | 30 | 1.00× | 231.66 | 0.232 | **1.00×** |
| **Hindi** | 154 | **5.13×** | 1645.46 | 1.645 | **7.10×** |
| **Marathi** | 150 | **5.00×** | 1014.54 | 1.015 | **4.38×** |

**Key takeaway:** If a regional-language sentence requires $k pprox 5	imes$ more tokens than English for the exact same meaning, prefill compute scales at least linearly (and super-linearly with attention length and CPU scheduling shifts), making the user wait **4.4× to 7.1× longer** before the very first word appears (**1.02–1.65 s** instead of **0.23 s**). Worse still, in the Marathi log, Qwen2.5's byte-level BPE tokenized Devanagari into raw UTF-8 bytes and emitted an incomplete multi-byte character (`सोमवारी मध्ये स्ट¥`) at the 16-token cutoff—burning the entire output budget on ~3 words. Even on a fast Snapdragon 8s Gen 3, poor tokenizer fertility destroys both latency and usable output length for Indic users.

---

## 5. Heat Test (Sustained Load Without Cooldown)

Five consecutive decode runs (`-p 0 -n 256 -r 5`, `Q4_K_M`, 4 threads, zero cooldown between reps) from `logs/heat_test.json` and `logs/heat_test.txt`:

| Repetition | Decode Speed (`tg256`, tok/s) | Change vs. Peak (Rep 2) |
| :---: | :---: | :---: |
| **Rep 1** | 46.02 | -14.7% |
| **Rep 2** | **53.97** (Peak) | 0.0% |
| **Rep 3** | **36.90** (Min) | **-31.6%** |
| **Rep 4** | 44.31 | -17.9% |
| **Rep 5** | 38.17 | -29.3% |
| **Mean ± Std** | **43.87 ± 6.85** | — |

**Observation:** Speed ramped up on Rep 2 (`53.97 tok/s`) once the CPU frequency governor boosted clocks, then exhibited a classic mobile DVFS/thermal sawtooth—dropping **31.6%** to `36.90 tok/s` on Rep 3 and settling at `38.17 tok/s` on Rep 5 (**17.0% slower** than Rep 1). The phone back felt `Mildly warm` after the run. Importantly, even at the throttled floor (`36.90 tok/s`), sustained speed remains well above the 10 tok/s readability threshold on this chipset.

---

## 6. Analysis

### 1. Best thread count & why more threads stop helping
- **Q4_K_M** peaked at **4 threads (`52.52 tok/s`)**, dropping **26.7%** to `38.51 tok/s` at 6 threads. **Q8_0** peaked even earlier at **2 threads (`50.19 tok/s`)**, falling to `43.73 tok/s` at 4 threads and `32.59 tok/s` at 6 threads.
- **Why:** The Snapdragon 8s Gen 3 is a heterogeneous big.LITTLE SoC (`1× X4 + 4× A720 + 3× A520`). Up to 4 threads fit cleanly on the fast Prime/Performance cores. At 6 threads, at least one thread spills onto a slower Cortex-A520 efficiency core; because `llama.cpp` synchronizes all threads via a barrier at every layer/op, the fast cores stall waiting for the slowest thread (straggler effect). On top of that, decode is memory-bandwidth bound, so extra threads add cache contention and OpenMP synchronization overhead without increasing LPDDR5X bandwidth.

### 2. Q4_K_M vs. Q8_0: speed, size, and keyboard trade-off
- **Size & RAM:** `Q4_K_M` is **27.5% smaller on disk** (`462.96 MiB` vs. `638.74 MiB`, `1.38×` smaller) and uses **38.8% less peak RAM** (`739.27 MiB` vs. `1207.21 MiB`, `1.63×` smaller).
- **Speed (an important hardware nuance):**
  - On **decode (`tg128`)**, `Q4_K_M` is **20.1% faster at 4 threads** (`52.52` vs. `43.73 tok/s`) and **4.6% faster** comparing each model's best thread count (`52.52` at t=4 vs. `50.19` at t=2), because decode streams weights from RAM and `Q4_K_M` transfers far fewer bytes.
  - Unexpectedly, on **prefill (`pp128`)**, `Q8_0` was **1.88×–3.89× faster** (`255.33` vs. `136.10 tok/s` at t=4; `317.75` vs. `81.72 tok/s` at t=2). This is explained by our CPU flags (`MATMUL_INT8 = 1`, `DOTPROD = 1`): ARMv9 cores natively execute 8-bit integer dot-product/matrix instructions (`SDOT`/`SMMLA`), so `Q8_0`'s uniform 8-bit blocks map straight into SIMD pipelines during compute-bound prefill, whereas `Q4_K_M`'s nested super-block scales require extra bit-unpacking work.
- **Verdict:** I would **choose `Q4_K_M`** for TokenFair without hesitation—`Q8_0` breaches the 1 GB RAM ceiling (`1207 MiB`) and risks Android `lmkd` background kills, while `Q4_K_M` stays safely at `739 MiB` and delivers faster streaming decode. Before shipping, I would verify **rewrite quality on Indic scripts** (especially grammar, politeness, and hallucination rates on Hindi/Marathi/Kannada) to confirm 4-bit quantization doesn't degrade low-resource language fidelity.

### 3. Prefill vs. decode speed per token
- **Prefill (`pp`) is consistently faster per token than decode (`tg`)**: at 4 threads, `Q4_K_M` runs `pp128` at **136.10 tok/s** vs. `tg128` at **52.52 tok/s** (**2.59× faster**), and `Q8_0` runs `pp128` at **255.33 tok/s** vs. `tg128` at **43.73 tok/s** (**5.84× faster**).
- **Why:** During prefill, all prompt tokens are processed together as batched matrix–matrix multiplications (GEMM), so each model weight loaded from RAM is reused across all 128 tokens (high arithmetic intensity, compute-bound). During decode, generating 1 token is a matrix–vector multiplication (GEMV): the CPU must read the entire ~463–639 MiB of weights from RAM just to produce a single token, hitting the LPDDR5X memory-bandwidth wall.

### 4. Speed-limited vs. memory-limited on this phone
- On this 8 GB Xiaomi 14 Civi (`2.3 GiB` free RAM before launch), `Q4_K_M` is comfortably within both budgets (`52.5 tok/s` decode, `739 MiB` peak RAM), but **memory is the tighter production constraint**—and for `Q8_0` (`1207 MiB`) memory is an outright blocker. Because `REPACK = 1` adds ~276 MiB of overhead on top of the `463 MiB` `Q4_K_M` file, an Android keyboard IME service (which shares RAM with the foreground app like WhatsApp or Chrome) is far more likely to be evicted by Android's Low Memory Killer (`lmkd`) on typical 4–6 GB user phones than to feel "too slow" in English.

### 5. Regional-language wait penalty & implications for TokenFair
- Hindi took **7.10× longer** (`1.645 s` vs. `0.232 s`) and Marathi took **4.38× longer** (`1.015 s` vs. `0.232 s`) than English for the exact same sentence, driven directly by a **5.0×–5.1× token inflation** (`150–154` vs. `30` tokens).
- This proves that **tokenizer fertility directly multiplies on-device latency and battery drain**. TokenFair's custom Indic-fair tokenizer (cutting fertility from ~5× down toward ~1.2–1.5×) would give a **3×–4× real-world TTFT and generation-time speedup** on Indic text—a larger gain than any CPU flag or quantization tweak alone.

### 6. User experience tapping "Formal" on a 50-token message vs. reference targets

| Reference Target | Measured (`Q4_K_M`, t=4) | Measured (`Q8_0`, t=4) | Verdict (`Q4_K_M`) |
| :--- | :---: | :---: | :---: |
| **Decode ≥ 10 tok/s** | **52.52 tok/s** (36.90 throttled) | 43.73 tok/s (50.19 at t=2) | **PASS** (5.25× target) |
| **TTFT ≤ 2.0 s (50-tok prompt)** | **0.37–0.61 s** warm; **1.58–1.82 s** cold | 0.13–0.20 s warm; 1.51–1.58 s cold | **PASS** (tight on cold start) |
| **Peak RAM < 1 GB (1,024 MiB)** | **739.27 MiB** | **1207.21 MiB** | **PASS (Q4) / FAIL (Q8)** |

- **Real user feel on Xiaomi 14 Civi (`Q4_K_M`):** Tapping "Formal" on a 50-token English message feels snappy—on a warm service, text begins streaming in **~0.4–0.6 s** and finishes a 50-token rewrite in **~1.4–1.6 s** total (faster than human reading speed). On a cold first tap (lazy load), the user waits **~1.6–1.8 s** before the first word appears—barely passing the 2 s bar. However, if the *same* 50-word message is in Hindi or Marathi (~250 tokens under Qwen2.5's default tokenizer), warm TTFT jumps to **~3.0 s** (cold **~4.2 s**), missing the 2 s target—which reinforces why TokenFair needs both **lazy-loaded `Q4_K_M` (with smaller context `n_ctx=512–1024`)** and a **fair Indic tokenizer**.

---

## 7. Limits of This Test

1. **High-end device bias:** The Xiaomi 14 Civi (Snapdragon 8s Gen 3, 8 GB RAM) is an upper-midrange/flagship-adjacent phone; budget 4 GB devices with Cortex-A55/A76 cores will see significantly slower speeds and tighter `lmkd` memory kills.
2. **Unpinned big.LITTLE scheduling:** `llama-bench` ran with `cpu_mask = 0x0`, allowing Android's scheduler to migrate threads across X4, A720, and A520 cores mid-run—visible in the high variance on `Q4_K_M` `pp20` (`58.7–155.6 tok/s`) and `Q8_0` `pp100` (`237.3–603.3 tok/s`).
3. **Termux CLI vs. Android IME Service:** Running standalone C++ binaries in Termux skips Android JNI marshaling, IME UI rendering, and memory competition from an active foreground app (e.g., WhatsApp/Instagram).
4. **Default context & repacking overhead:** `llama-completion` ran with default `n_ctx = 32768`, and `REPACK = 1` increased RSS by ~276–568 MiB over the GGUF file size; production TokenFair with `n_ctx = 512` and tuned mmap/repack settings could cut RAM further.
5. **No hardware thermal telemetry:** Termux cannot read kernel thermal zone sensors directly on non-rooted Android 16, so thermal throttling was inferred from throughput decay rather than exact SoC °C readings.
