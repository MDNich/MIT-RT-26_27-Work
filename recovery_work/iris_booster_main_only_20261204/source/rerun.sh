#!/usr/bin/env bash
set -euo pipefail
study_dir="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/Library/TeX/texbin:$PATH"
cd "$study_dir"
mkdir -p work results/native figures docs/slides
python3 -u source/analyze.py
python3 -u source/run_native_checks.py
python3 source/plot_results.py
cd docs/slides
latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-main-only.tex
cd "$study_dir"
python3 source/package_deck.py
