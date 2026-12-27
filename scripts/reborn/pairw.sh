#!/bin/bash
# Interleaved comparison of switches while Cole runs, jumps and shoots (the real mode: 60 fps limit), with the GPU clock:
#   pairw.sh <tag> <rounds> <common "K=V;..."> <variant A> <variant B> ...   ("-" = nothing extra). Env: BUILD, SECS (75)
cd "$(dirname "$0")/../.."; tag=$1; n=$2; common=$3; shift 3
for r in $(seq 1 $n); do i=0; for v in "$@"; do i=$((i+1)); nm="${tag}_${i}_$r"; x="$common"; [ "$v" != "-" ] && x="$x;$v"
  powershell -NoProfile -File scripts/reborn/run_reborn.ps1 -Name $nm -Seconds ${SECS:-75} -Build ${BUILD:-build-vr} -WalkAt 25 -SaveSrc work/savedata -Keys "14:0x4000" -Extra "$x" > build/$nm.txt & p=$!
  sleep 40; g=$(python scripts/reborn/gpufreq.py 30 0.25 | head -1); wait $p
  echo "$v | $(python scripts/reborn/fpct.py $nm -n 8 | cut -c12-90) | ${g:10:40}"; done; done
