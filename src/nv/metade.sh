# metade.sh <first> <last> <kind> <seconds> : halves the range in which the kept lines cure the failure
ROOT=$(cd "$(dirname "$0")/../.." && pwd); WROOT=$(cygpath -m "$ROOT")
lo=$1; hi=$2; t0=$SECONDS; while [ $((hi-lo)) -gt 1 ] && [ $((SECONDS-t0)) -lt $4 ]; do mid=$(((lo+hi)/2)); r=$(bash $ROOT/build/nv/tenta.sh $lo $mid $3); echo "$r"; case "$r" in *": ok"*) hi=$mid;; *BAD*) lo=$mid;; *) echo undecided; break;; esac; done; echo "range $lo $hi"
