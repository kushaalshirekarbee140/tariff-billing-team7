#!/bin/bash
# Runs the full workflow: data -> tests -> billing -> log check
cd "$(dirname "$0")/.." || exit 1
[ -d venv ] && source venv/bin/activate
LOG=logs/workflow.log
echo "=== Run started: $(date) ===" >> "$LOG"
python3 scripts/generate_data.py >> "$LOG" 2>&1
python3 tests/test_billing.py | tee reports/test_results.txt >> "$LOG" || { echo "TESTS FAILED" >> "$LOG"; exit 1; }
python3 scripts/billing.py >> "$LOG" 2>&1
echo "Warnings this run: $(grep -c WARNING logs/billing.log)" >> "$LOG"
echo "=== Run finished: $(date) ===" >> "$LOG"
