# jogo.sh "<extra K=V;...>" : closes a bench game left open, opens a new one at Archer Square (reference view) and waits until it obeys cmd.sh. Runs the game itself in the background.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
S="$WROOT/scripts/reborn/bench"; B=$ROOT/build
[ -f $B/cmd.out ] && tasklist | grep -qi infam && echo quit > $B/cmd.txt; for i in $(seq 1 25); do tasklist | grep -qi "infam" || break; sleep 1; done
[ -f $B/cmd.out ] && ! tasklist | grep -qi infam && powershell -NoProfile -File "$S/limpa.ps1"
tasklist | grep -qi "infam" && { echo "jogo aberto (nao e meu?)"; exit 1; }
rm -f $B/cmd.out $B/cmd.txt; X="BENCH_SHOT=$WROOT/build\\foto_req;LOOK_HLSL=$S/look.hlsl;UPSCALER=dlss_quality;TEX_ANISO=16;TEX_HD=1;LOOK=0;LIGHTS=0;MODERN=0;PS3_SOFT=0;SHADOW_HD=0;PS3_LANG=english;TEX_HD_PACK=$WROOT/build\\ia\\texturas-hd\\texturas.pak"; [ -n "$1" ] && X="$X;$1"
PRACA=${PRACA:-58} PONTO="${PONTO--20279,-16290 -20650,-16480}" nohup powershell -NoProfile -Command "& '$S/praca.ps1' -Tag praca -Build ${BUILD:-build-norm} -Do aovivo.py -X '$X'" > $B/jogo_praca.txt 2>&1 &
for i in $(seq 1 115); do [ -f $B/cmd.out ] && { echo "pronto em $i s"; exit 0; }; sleep 1; done; echo "ainda nao"
