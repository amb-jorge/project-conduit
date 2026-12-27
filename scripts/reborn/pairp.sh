#!/bin/bash
# Power of switches at the real frame rate (60, 1080p -> 2K), city scene standing still: pairp.sh <tag> <rounds> <common "K=V;..."> <variant> ...
# ("-" = nothing extra). Env: BUILD, SECS (50), WALK (seconds: from then on he runs and shoots).
cd "$(dirname "$0")/../.."; tag=$1; n=$2; common=$3; shift 3; S=${SECS:-50}
for r in $(seq 1 $n); do i=0; for v in "$@"; do i=$((i+1)); nm="${tag}_${i}_$r"; x="RES_SCALE=1.5;OUT_SCALE=2;VBLANK_HZ=auto;LOD_CLASS_SCALE=1"; [ "$common" != "-" ] && x="$x;$common"; [ "$v" != "-" ] && x="$x;$v"
  powershell -NoProfile -File scripts/reborn/run_reborn.ps1 -Name $nm -Seconds $S -Build ${BUILD:-build-vr} -WalkAt ${WALK:-0} -SaveSrc work/savedata -Keys "14:0x4000" -Extra "$x" > /dev/null & p=$!
  sleep 27; w=$(powershell -NoProfile -File scripts/reborn/watts.ps1 $((S - 32))); wait $p
  echo "$v | $w | $(python scripts/reborn/fpct.py $nm -n 4 | cut -c12-70) | $(grep -a 'TELEM-CPU' build/$nm.err.txt | tail -1 | grep -oE 'process [0-9]+%') | holes $(grep -ao 'late holes played [0-9]*' build/$nm.err.txt | tail -3 | grep -oE '[0-9]+$' | tr '\n' ' ')"; done; done
