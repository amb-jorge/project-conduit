# menu.sh <photo prefix> key key ...: opens the game's Settings page, presses the keys one by one (each 0.2 s) and photographs; p<name> = photo
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); WROOT=$(cygpath -m "$ROOT")
B=$ROOT/build; S="$WROOT/scripts/reborn/bench"
for k in "$@"; do case $k in open) bash "$S/cmd.sh" "i g_uiov_request 1" "wait 0.6";; p*) bash "$S/cmd.sh" "wait 0.4" "shot ${k#p}";; *) echo "$k 4" > $B/drive.pad.txt; sleep 0.45;; esac; done
