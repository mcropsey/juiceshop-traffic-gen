#!/bin/bash
# Run all Juice Shop baseline scripts once per hour.
# Logs to /home/mcropsey/juice/logs/juice_baseline.log

LOG_FILE="/home/mcropsey/juice/logs/juice_baseline.log"
BASELINE_DIR="/home/mcropsey/juice/baseline"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Prefer the repo venv if present, else system python3.
if [ -f "/home/mcropsey/juice/.venv/bin/python3" ]; then
    PYTHON="/home/mcropsey/juice/.venv/bin/python3"
else
    PYTHON="python3"
fi

{
    echo "[$TIMESTAMP] Starting Juice Shop baseline training data generation..."
    cd "$BASELINE_DIR" || exit 1

    for i in {01..10}; do
        SCRIPT=$(ls baseline_${i}_*.py 2>/dev/null)
        if [ -z "$SCRIPT" ]; then
            echo "[$TIMESTAMP] Baseline $i: Script not found"
            continue
        fi

        if timeout 20 "$PYTHON" "$SCRIPT" > /dev/null 2>&1; then
            echo "[$TIMESTAMP] Baseline $i: SUCCESS"
        else
            echo "[$TIMESTAMP] Baseline $i: FAILED/TIMEOUT"
        fi
    done

    echo "[$TIMESTAMP] Baseline training run complete"
} >> "$LOG_FILE" 2>&1

# Ongoing learning: new consumers every run (see run_learning_slice.sh)
"$(dirname "$(readlink -f "$0")")/run_learning_slice.sh"
