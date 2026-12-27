#!/bin/bash
# Interleaved comparison of switches in the static city scene, with the GPU clock:  pair.sh <tag> <rounds> <common "K=V;K=V"> <variant A> <variant B> ...
# (variant "-" = nothing extra). Env: BUILD (default build-p2), SECS (55).
cd "$(dirname "$0")/../.."; tag=$1; n=$2; common=$3; shift 3
for r in $(seq 1 $n); do i=0; for v in "$@"; do i=$((i+1)); nm="${tag}_${i}_$r"; x="$common"; [ "$v" != "-" ] && x="$x;$v"
  powershell -NoProfile -File scripts/reborn/run_reborn.ps1 -Name $nm -Seconds ${SECS:-55} -Build ${BUILD:-build-p2} -SaveSrc work/savedata -Keys "14:0x4000" -Extra "$x" > build/$nm.txt & p=$!
  sleep $(( ${SECS:-55} - 18 )); g=$(python scripts/reborn/gpufreq.py 12 0.25 | head -1); wait $p
  cpu=$(grep -oE "cpu [0-9]+" build/$nm.txt); f=$(python scripts/reborn/fpct.py $nm -n 4 | cut -c12-70); m=$(grep -a "FRAMEPCT\] t=" build/$nm.err.txt | tail -1 | grep -oE "gpu [0-9.]+ rcpu [0-9.]+"); echo "$v | $f | $m | $cpu | ${g:10:70}"; done; done
