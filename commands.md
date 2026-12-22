# Exact Commands Run (`llama.cpp` commit `de66854`)

Every command below runs cleanly on a fresh F-Droid Termux installation (Android 16, 64-bit ARM).

## 1. Install Termux Build Tools
```bash
pkg update -y && pkg upgrade -y
pkg install -y git cmake clang make wget python
```

## 2. Clone and Build `llama.cpp` (Pinned to Tested Commit `de66854`)
```bash
cd ~
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
git checkout de66854
git rev-parse --short HEAD

cmake -B build -DLLAMA_CURL=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build build --config Release --target llama-cli llama-bench llama-completion -j 4
ls -lh build/bin
```

## 3. Download Qwen2.5-0.5B-Instruct GGUF Models (`Q4_K_M` & `Q8_0`)
```bash
mkdir -p ~/models && cd ~/models
wget -c https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf
wget -c https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q8_0.gguf
ls -lh
```

## 4. Record Device Info & First Generation (Cold + Warm Load Times)
```bash
mkdir -p ~/tf_logs
cd ~/llama.cpp

# Step 4: Q4_K_M cold and warm runs
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 64 -no-cnv   -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee ~/tf_logs/step4_q4_cold.txt
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 64 -no-cnv   -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee ~/tf_logs/step4_q4_warm.txt

# Step 4: Q8_0 cold and warm runs
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q8_0.gguf -t 4 -n 64 -no-cnv   -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee ~/tf_logs/step4_q8_cold.txt
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q8_0.gguf -t 4 -n 64 -no-cnv   -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee ~/tf_logs/step4_q8_warm.txt
```

## 5. Thread Sweep Benchmark (`pp128`, `tg128`, 3 Repetitions)
```bash
sleep 120
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf   -p 128 -n 128 -t 1,2,4,6 -r 3 -o json -oe md > ~/tf_logs/q4_bench.json 2> ~/tf_logs/q4_bench.txt

sleep 150
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q8_0.gguf   -p 128 -n 128 -t 1,2,4,6 -r 3 -o json -oe md > ~/tf_logs/q8_bench.json 2> ~/tf_logs/q8_bench.txt
```

## 6. Time to First Token (TTFT) & Real-Prompt Verification
```bash
sleep 120
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf   -p 20,100,300 -n 0 -t 4 -r 3 -o json -oe md > ~/tf_logs/q4_ttft.json 2> ~/tf_logs/q4_ttft.txt

sleep 60
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q8_0.gguf   -p 20,100,300 -n 0 -t 4 -r 3 -o json -oe md > ~/tf_logs/q8_ttft.json 2> ~/tf_logs/q8_ttft.txt

# Hand verification (~83-token prompt)
PROMPT_100="Rewrite the following casual message into a clear and professional email to a university professor explaining why the team needs two additional days to complete the mobile benchmarking assignment. Mention that we are running on-device inference tests across multiple thread counts, verifying time to first token, measuring peak memory usage under real Android constraints, and checking whether thermal throttling affects sustained generation speed when users send back-to-back messages on an offline keyboard."
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 16 -no-cnv -p "$PROMPT_100" 2>&1 | tee ~/tf_logs/step6_verify_q4.txt
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q8_0.gguf -t 4 -n 16 -no-cnv -p "$PROMPT_100" 2>&1 | tee ~/tf_logs/step6_verify_q8.txt
```

## 7. Peak RAM (`VmHWM`) Measurement
```bash
# Example command (wrapped in measure_ram() helper inside scripts/run_all.sh polling every 0.1s)
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -p 128 -n 128 -t 4 -r 1 > /dev/null 2>&1 &
PID=$!
while kill -0 "$PID" 2>/dev/null; do grep VmHWM /proc/"$PID"/status 2>/dev/null; sleep 0.1; done | tail -1
```
*(Repeated for `Q8_0` at `p128, n128, t=4` and `Q4_K_M` at `p512, n128, t=4`.)*

## 8. English vs. Hindi vs. Marathi Comparison
```bash
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 16 -no-cnv   -p "Rewrite politely: On Monday, scientists from the Stanford University School of Medicine announced the invention of a new diagnostic tool that can sort cells by type."
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 16 -no-cnv   -p "Rewrite politely: सोमवार को, स्टैनफोर्ड यूनिवर्सिटी स्कूल ऑफ मेडिसिन के वैज्ञानिकों ने एक नए नैदानिक उपकरण के आविष्कार की घोषणा की जो कोशिकाओं को प्रकार के अनुसार अलग कर सकता है।"
./build/bin/llama-completion -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf -t 4 -n 16 -no-cnv   -p "Rewrite politely: सोमवारी, स्टॅनफोर्ड युनिव्हर्सिटी स्कूल ऑफ मेडिसिनमधील शास्त्रज्ञांनी एका नवीन निदान साधनाच्या शोधाची घोषणा केली जी पेशींना प्रकारानुसार वेगळे करू शकते."
```

## 9. Heat Test (5 Consecutive Runs, No Cooldown)
```bash
sleep 150
./build/bin/llama-bench -m ~/models/qwen2.5-0.5b-instruct-q4_k_m.gguf   -p 0 -n 256 -t 4 -r 5 -o json -oe md > ~/tf_logs/heat_test.json 2> ~/tf_logs/heat_test.txt
```

## 10. Generate CSV and Charts
```bash
python3 scripts/generate_results.py
```
