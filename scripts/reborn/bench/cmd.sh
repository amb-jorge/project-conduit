# cmd.sh "line" "line"... : send to aovivo.py and wait
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
B0=$ROOT/build/cmd.out; [ -f $B0 ] || { echo "not ready"; exit 1; }; B=$ROOT/build; n=$(grep -c done $B/cmd.out); printf '%s\n' "$@" > $B/cmd.tmp; mv $B/cmd.tmp $B/cmd.txt; for i in $(seq 1 600); do [ "$(grep -c done $B/cmd.out)" -gt "$n" ] && break; sleep 0.1; done; grep ERR $B/cmd.out
