"""Print the reborn launcher's switches (installer/infamous.toml [launch].env) as K=V lines, with ours on top. Needs Python 3.11+."""
import os, tomllib
root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
env = tomllib.load(open(os.path.join(root, "reborn", "installer", "infamous.toml"), "rb"))["launch"]["env"]
# values of the manifest that our engine has outgrown (measured, see PROGRESS.md)
env["VTX_ASYNC_MIN"] = "24"   # Ronda 23: was 64. The walk of the command list -0.25 ms at the bridge
env["SPURS_HOT_WIDS"] = "2,5,6,7,8,9,10"   # 01/2027: was 2,6,9. Six of the seven lanes of the last visibility list slept while one did it all: 1.2 -> 0.7 ms of waiting a frame
for k, v in env.items():
    print(f"{k}={v}")
