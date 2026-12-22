#!/data/data/com.termux/files/usr/bin/bash
set -u

LLAMA_DIR="$HOME/llama.cpp"
MODEL_DIR="$HOME/models"
LOGDIR="$HOME/tf_logs"
mkdir -p "$LOGDIR"

Q4="$MODEL_DIR/qwen2.5-0.5b-instruct-q4_k_m.gguf"
Q8="$MODEL_DIR/qwen2.5-0.5b-instruct-q8_0.gguf"
BENCH="$LLAMA_DIR/build/bin/llama-bench"

if [ -x "$LLAMA_DIR/build/bin/llama-completion" ]; then
  CLI="$LLAMA_DIR/build/bin/llama-completion"
  CLI_MODE="-no-cnv"
else
  CLI="$LLAMA_DIR/build/bin/llama-cli"
  CLI_MODE="-st"
fi

echo "=== DEVICE & BUILD INFO ===" | tee "$LOGDIR/device_info.txt"
{
  echo "Date: $(date)"
  echo "llama.cpp commit: $(git -C "$LLAMA_DIR" rev-parse --short HEAD)"
  echo "Model: $(getprop ro.product.model)"
  echo "Manufacturer: $(getprop ro.product.manufacturer)"
  echo "Android version: $(getprop ro.build.version.release)"
  echo "SoC/Hardware: $(getprop ro.soc.model) / $(getprop ro.board.platform)"
  echo "CPU cores: $(nproc)"
  free -h
  df -h "$HOME"
  ls -lh "$MODEL_DIR"/*.gguf
} >> "$LOGDIR/device_info.txt"

"$CLI" -m "$Q4" -t 4 -n 64 $CLI_MODE -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee "$LOGDIR/step4_q4_cold.txt"
"$CLI" -m "$Q4" -t 4 -n 64 $CLI_MODE -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee "$LOGDIR/step4_q4_warm.txt"
"$CLI" -m "$Q8" -t 4 -n 64 $CLI_MODE -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee "$LOGDIR/step4_q8_cold.txt"
"$CLI" -m "$Q8" -t 4 -n 64 $CLI_MODE -p "Write one polite sentence asking a teacher for more time." 2>&1 | tee "$LOGDIR/step4_q8_warm.txt"

sleep 120
"$BENCH" -m "$Q4" -p 128 -n 128 -t 1,2,4,6 -r 3 -o json -oe md > "$LOGDIR/q4_bench.json" 2> "$LOGDIR/q4_bench.txt"
sleep 150
"$BENCH" -m "$Q8" -p 128 -n 128 -t 1,2,4,6 -r 3 -o json -oe md > "$LOGDIR/q8_bench.json" 2> "$LOGDIR/q8_bench.txt"

BEST_T=$(python3 -c '
import json
data = json.load(open("'"$LOGDIR"'/q4_bench.json"))
tg = [r for r in data if r.get("n_gen", 0) == 128 and r.get("n_prompt", 0) == 0]
print(max(tg, key=lambda x: x["avg_ts"])["n_threads"] if tg else 4)
')
echo "Detected BEST_T for Q4 decode = $BEST_T" | tee -a "$LOGDIR/device_info.txt"

sleep 120
"$BENCH" -m "$Q4" -p 20,100,300 -n 0 -t "$BEST_T" -r 3 -o json -oe md > "$LOGDIR/q4_ttft.json" 2> "$LOGDIR/q4_ttft.txt"
sleep 60
"$BENCH" -m "$Q8" -p 20,100,300 -n 0 -t "$BEST_T" -r 3 -o json -oe md > "$LOGDIR/q8_ttft.json" 2> "$LOGDIR/q8_ttft.txt"

PROMPT_100="Rewrite the following casual message into a clear and professional email to a university professor explaining why the team needs two additional days to complete the mobile benchmarking assignment. Mention that we are running on-device inference tests across multiple thread counts, verifying time to first token, measuring peak memory usage under real Android constraints, and checking whether thermal throttling affects sustained generation speed when users send back-to-back messages on an offline keyboard."
"$CLI" -m "$Q4" -t "$BEST_T" -n 16 $CLI_MODE -p "$PROMPT_100" 2>&1 | tee "$LOGDIR/step6_verify_q4.txt"
"$CLI" -m "$Q8" -t "$BEST_T" -n 16 $CLI_MODE -p "$PROMPT_100" 2>&1 | tee "$LOGDIR/step6_verify_q8.txt"

: > "$LOGDIR/peak_ram.txt"
measure_ram() {
  local label="$1"; shift
  "$@" > /dev/null 2>&1 &
  local PID=$!
  local peak=""
  while kill -0 "$PID" 2>/dev/null; do
    local val
    val=$(grep VmHWM /proc/"$PID"/status 2>/dev/null)
    [ -n "$val" ] && peak="$val"
    sleep 0.1
  done
  wait "$PID" 2>/dev/null
  echo "$label | $peak" | tee -a "$LOGDIR/peak_ram.txt"
}

measure_ram "Q4_K_M_p128_n128_t4"     "$BENCH" -m "$Q4" -p 128 -n 128 -t 4 -r 1
measure_ram "Q4_K_M_p128_n128_tBest"  "$BENCH" -m "$Q4" -p 128 -n 128 -t "$BEST_T" -r 1
measure_ram "Q8_0_p128_n128_t4"       "$BENCH" -m "$Q8" -p 128 -n 128 -t 4 -r 1
measure_ram "Q8_0_p128_n128_tBest"    "$BENCH" -m "$Q8" -p 128 -n 128 -t "$BEST_T" -r 1
measure_ram "Q4_K_M_p512_n128_tBest"  "$BENCH" -m "$Q4" -p 512 -n 128 -t "$BEST_T" -r 1

EN_SENT="On Monday, scientists from the Stanford University School of Medicine announced the invention of a new diagnostic tool that can sort cells by type."
HI_SENT="सोमवार को, स्टैनफोर्ड यूनिवर्सिटी स्कूल ऑफ मेडिसिन के वैज्ञानिकों ने एक नए नैदानिक उपकरण के आविष्कार की घोषणा की जो कोशिकाओं को प्रकार के अनुसार अलग कर सकता है।"
MR_SENT="सोमवारी, स्टॅनफोर्ड युनिव्हर्सिटी स्कूल ऑफ मेडिसिनमधील शास्त्रज्ञांनी एका नवीन निदान साधनाच्या शोधाची घोषणा केली जी पेशींना प्रकारानुसार वेगळे करू शकते."

{
  echo "--- ENGLISH ---"
  "$CLI" -m "$Q4" -t "$BEST_T" -n 16 $CLI_MODE -p "Rewrite politely: $EN_SENT" 2>&1
  echo "--- HINDI ---"
  "$CLI" -m "$Q4" -t "$BEST_T" -n 16 $CLI_MODE -p "Rewrite politely: $HI_SENT" 2>&1
  echo "--- MARATHI ---"
  "$CLI" -m "$Q4" -t "$BEST_T" -n 16 $CLI_MODE -p "Rewrite politely: $MR_SENT" 2>&1
} | tee "$LOGDIR/step8_lang_compare.txt"

sleep 150
"$BENCH" -m "$Q4" -p 0 -n 256 -t "$BEST_T" -r 5 -o json -oe md > "$LOGDIR/heat_test.json" 2> "$LOGDIR/heat_test.txt"
