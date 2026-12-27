#!/bin/bash
# Interleaved comparison of BUILDS in the static city scene (720p, no limit): pairb.sh <tag> <rounds> <common "K=V;..."> <build A> <build B> ...
cd "$(dirname "$0")/../.."; tag=$1; n=$2; common=$3; shift 3
for r in $(seq 1 $n); do i=0; for b in "$@"; do i=$((i+1)); nm="${tag}_${i}_$r"
  powershell -NoProfile -File scripts/reborn/run_reborn.ps1 -Name $nm -Seconds ${SECS:-48} -Build $b -SaveSrc work/savedata -Keys "14:0x4000" -Extra "$common" > build/$nm.txt
  echo "$b | $(python scripts/reborn/fpct.py $nm -n 5 | cut -c12-140) | $(grep -oE 'cpu [0-9]+' build/$nm.txt)"; done; done
