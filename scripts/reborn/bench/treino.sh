# treino.sh ponte|cidade : one PGO training run of build-gen; the profile ends up in build/pgo_<name>_ok.profraw
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
S="$WROOT/scripts/reborn/bench"; R=$ROOT; PY=${PY:-python}; n=$1; cd $R
tasklist | grep -qi "infam\|clang" && { echo "ocupado"; exit 1; }
P="$WROOT/build\\pgo_$n.profraw"; rm -f build/pgo_$n.profraw build/pgo_${n}_ok.profraw
$PY scripts/reborn/profkeep.py build/pgo_$n.profraw ${T:-420} > build/pgo_$n.keep.txt 2>&1 &
K=$!
if [ $n = ponte ]; then
  PROF_BUILD=build-gen $PY scripts/reborn/ponte.py treino -b build-gen -s ${SEG:-100} -save 'work\savedata_bridge' -x "RES_SCALE=2;VBLANK_HZ=1000;UI_FPS_CAP=0;RFBOUND=1;LLVM_PROFILE_FILE=$P" 2>&1 | tail -2 | cut -c1-300
else
  BUILD=build-gen bash "$S/jogo.sh" "LOOK=6;LIGHTS=2;MODERN=3;PS3_SOFT=2;MATERIALS=2;SHADOW_HD=2;LLVM_PROFILE_FILE=$P"
  $PY scripts/reborn/route.py "-18900,-15900 -19600,-16100 -20279,-16290 -20650,-16480" 250 80 | tail -1; sleep 35
  echo quit > build/cmd.txt; sleep 4
fi
kill $K 2>/dev/null; cat build/pgo_$n.keep.txt | tail -2; ls -la build/pgo_${n}*
