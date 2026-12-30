# tenta.sh <first> <last> <kinds> : opens the search build with those lines kept and says after ~50 s whether the known failure came
ROOT=$(cd "$(dirname "$0")/../.." && pwd); WROOT=$(cygpath -m "$ROOT")
cd $ROOT/build; export BUILD=build-p5 PROF_BUILD=build-p5; bash fecha.sh > /dev/null; rm -f drive.err.txt
(nohup bash ../src/bench/jogo.sh "NV_KEEP=$1,$2,$3;RFBOUND=1;UPSCALER=off;RES_SCALE=2;VBLANK_HZ=1000;UI_FPS_CAP=0" > jogo.log 2>&1 &)
for i in $(seq 1 54); do sleep 1; b=$(grep -ac "null-write\|FATAL" drive.err.txt 2>/dev/null); [ "${b:-0}" -gt 1 ] && { echo "$1 $2 $3: BAD at $i s: $(grep -a "null-write\|FATAL" drive.err.txt | sed -n 2p | cut -c1-120)"; exit; }; grep -aq "v243C 300" drive.err.txt 2>/dev/null && { sleep 4; b=$(grep -ac "null-write\|FATAL" drive.err.txt); [ $b -gt 1 ] && echo "$1 $2 $3: BAD" || echo "$1 $2 $3: ok at $i s"; exit; }; done; echo "$1 $2 $3: not decided, $(tail -1 drive.err.txt | cut -c1-90)"
