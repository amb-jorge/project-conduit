# junta.sh out.png a b [c d]: 2 or 4 photos side by side (crop with CROP=w:h:x:y in photo pixels)
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
cd $ROOT/build/look; o=$1; shift; f=${CROP:+crop=$CROP,}scale=1280:-1; n=$#; I=""; F=""; k=0; for p in "$@"; do I="$I -i $p.bmp"; F="$F[$k]$f[v$k];"; k=$((k+1)); done
if [ $n = 2 ]; then F="$F[v0][v1]hstack"; else F="$F[v0][v1]hstack[x];[v2][v3]hstack[y];[x][y]vstack"; fi; ffmpeg -y -loglevel error $I -filter_complex "$F" $o
