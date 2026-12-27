"""Print the reborn launcher's switches (installer/infamous.toml [launch].env) as K=V lines. Needs Python 3.11+."""
import os, tomllib
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for k, v in tomllib.load(open(os.path.join(root, "reborn", "installer", "infamous.toml"), "rb"))["launch"]["env"].items():
    print(f"{k}={v}")
