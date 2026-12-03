#!/usr/bin/env bash
set -euo pipefail
study_dir="$(cd "$(dirname "$0")/.." && pwd)"
or_jar="${OR_JAR:-$study_dir/../../../ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar}"
export PATH="/Library/TeX/texbin:$PATH"
cd "$study_dir"
mkdir -p work results figures docs/slides
python3 source/provenance.py "$or_jar"
javac -encoding UTF-8 -cp "$or_jar" -d work source/AuditIris.java
java -Xmx2g -Djava.awt.headless=true -cp "work:$or_jar" AuditIris . > work/native_run.log 2>&1
python3 -u source/dispersion.py > work/dispersion.log 2>&1
python3 source/plot_results.py > work/plot.log 2>&1
cd docs/slides
latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-dispersion.tex
cd "$study_dir"
python3 source/package_deck.py
