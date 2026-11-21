#!/usr/bin/env bash
set -euo pipefail
study_dir="$(cd "$(dirname "$0")/.." && pwd)"
or_jar="${OR_JAR:-/Users/mdn/Developer/ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar}"
java_dir="${OR_JAVA_DIR:-/Users/mdn/Library/Java/JavaVirtualMachines/jdk-17.0.21+9/Contents/Home/bin}"
export PATH="/Library/TeX/texbin:$PATH"
mkdir -p "$study_dir/source/classes" "$study_dir/logs" "$study_dir/results" "$study_dir/plots"
"$java_dir/javac" -encoding UTF-8 -cp "$or_jar" -d "$study_dir/source/classes" "$study_dir/source/VelocityCases.java"
"$java_dir/java" -Xmx4g -Djava.awt.headless=true -cp "$study_dir/source/classes:$or_jar" VelocityCases "$study_dir" > "$study_dir/logs/native_run.log" 2>&1
python3 "$study_dir/source/plot_and_validate.py" > "$study_dir/logs/plot_and_validation.log" 2>&1
