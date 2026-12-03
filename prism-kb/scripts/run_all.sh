#!/usr/bin/env bash
# Full study: the SAME PRISM-KB configuration on every dataset / disorder.
# Runs 4 tasks in parallel (one core each).  Results -> results/<task>.md|json
set -u
cd "$(dirname "$0")/.."
R=${OUT:-results}; mkdir -p $R/logs
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cat <<JOBS | xargs -P ${JOBS:-4} -I{} bash -c '{}'
python3 run_benchmark.py --data data/abide --reps 2 --out $R > $R/logs/abide.log 2>&1
python3 run_benchmark.py --reps 3 --out $R > $R/logs/synthetic.log 2>&1
python3 run_benchmark.py --reps 3 --missing 0.3 --out $R > $R/logs/synthetic_missing.log 2>&1
python3 run_benchmark.py --data data/ds003478 --reps 3 --out $R > $R/logs/eeg.log 2>&1
python3 run_benchmark.py --data data/ds000030 --task SCHZ,CONTROL --reps 3 --out $R > $R/logs/cnp_scz.log 2>&1
python3 run_benchmark.py --data data/ds000030 --task BIPOLAR,CONTROL --reps 3 --out $R > $R/logs/cnp_bp.log 2>&1
python3 run_benchmark.py --data data/ds000030 --task ADHD,CONTROL --reps 3 --out $R > $R/logs/cnp_adhd.log 2>&1
python3 run_benchmark.py --data data/ds000030 --reps 3 --out $R > $R/logs/cnp_4class.log 2>&1
python3 run_benchmark.py --data data/fep --reps 3 --out $R > $R/logs/fep.log 2>&1
python3 scripts/run_pooled.py 3 > $R/logs/pooled.log 2>&1
python3 scripts/validate_bridge.py > $R/logs/bridge.log 2>&1
JOBS
python3 scripts/summarize.py
