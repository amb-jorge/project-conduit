# difere.sh out.png a b [a b ...] : |a-b| x4 of pictures in build/look, side by side (2 per row)
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
cd $ROOT/build/look; o=$1; shift; i=0; L=""
while [ $# -ge 2 ]; do ffmpeg -y -loglevel error -i $1.bmp -i $2.bmp -filter_complex "[0]format=gbrp[a];[1]format=gbrp[b];[a][b]blend=all_mode=difference,lutrgb=r=val*4:g=val*4:b=val*4,scale=1280:-1,format=rgb24" dif_$i.png; L="$L dif_$i.png"; i=$((i+1)); shift 2; done
if [ $i = 1 ]; then cp dif_0.png $o; elif [ $i = 2 ]; then ffmpeg -y -loglevel error -i dif_0.png -i dif_1.png -filter_complex hstack $o; else ffmpeg -y -loglevel error -i dif_0.png -i dif_1.png -i dif_2.png -i ${4:-dif_2.png} -filter_complex "[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack" $o; fi
