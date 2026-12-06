#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${OR_JAR:?Set OR_JAR to the corrected engine JAR recorded in results/engine.json}"
mkdir -p work/checks
javac -cp "$OR_JAR" -d work/checks source/NativeRecovery.java
javac -cp "work/checks:$OR_JAR" -d work/checks source/NativeStepConvergence.java
java -Xmx3g -Djava.awt.headless=true -cp "work/checks:$OR_JAR" NativeRecovery "$PWD" inputs/pilot-cases.csv results/pilot.jsonl .05
java -Xmx3g -Djava.awt.headless=true -cp "work/checks:$OR_JAR" NativeRecovery "$PWD" inputs/pilot-cases.csv results/pilot-ascents.jsonl .05 handoff
java -Xmx3g -Djava.awt.headless=true -cp "work/checks:$OR_JAR" NativeRecovery "$PWD" inputs/convergence-cases.csv results/native-convergence-dt0025.jsonl .025 handoff
java -Xmx3g -Djava.awt.headless=true -cp "work/checks:$OR_JAR" NativeStepConvergence "$PWD" inputs/convergence-cases.csv results/native-convergence-actual-dt000125.jsonl .00125 handoff
python3 source/recovery.py --input results/pilot-ascents.jsonl --output results/pilot-recovery.jsonl
python3 source/recovery.py --input results/pilot-ascents.jsonl --output results/pilot-recovery-dt0025.jsonl --dt .025
python3 source/recovery.py --input results/native-convergence-actual-dt000125.jsonl --output results/native-convergence-landings.jsonl
