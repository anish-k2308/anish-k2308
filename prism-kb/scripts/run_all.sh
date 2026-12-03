#!/usr/bin/env bash
# Full study: same PRISM-KB configuration on every dataset / disorder.
set -u
cd "$(dirname "$0")/.."
R=${OUT:-results}
python3 run_benchmark.py --reps 3 --out $R                                   # synthetic, 4 modalities, 4 classes
python3 run_benchmark.py --reps 3 --missing 0.3 --out $R                     # 30 % missing modalities
python3 run_benchmark.py --data data/ds000030 --task SCHZ,CONTROL --reps 3 --out $R
python3 run_benchmark.py --data data/ds000030 --task BIPOLAR,CONTROL --reps 3 --out $R
python3 run_benchmark.py --data data/ds000030 --task ADHD,CONTROL --reps 3 --out $R
python3 run_benchmark.py --data data/ds000030 --reps 3 --out $R               # 4-class
python3 run_benchmark.py --data data/ds003478 --reps 3 --out $R               # EEG depression
python3 run_benchmark.py --data data/abide --reps 2 --out $R                  # ASD, n~1000
