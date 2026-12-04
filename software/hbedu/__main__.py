"""Command line entry: run the digital twin of the v4 cell for one lot (one carrier of 9 dies) and write a log + plots.

    python -m hbedu run                         # normal lot: tool A -> B -> C
    python -m hbedu run --fault particle         # inject one or more faults (comma separated)
    python -m hbedu run --recipe recipes/default.json --out out/
    python -m hbedu faults                        # print the fault table
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import Recipe
from .sequencer import FAULT_TABLE, Sequencer
from .twin import FAULTS, DigitalTwin


def _plots(twin: DigitalTwin, seq: Sequencer, out: Path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping plots")
        return
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6), dpi=130)
    if "align" in twin.traces:
        for k, h in enumerate(twin.traces["align"]):
            ax[0].plot(range(len(h)), h, marker="o", label=f"attempt {k + 1}")
        ax[0].axhline(seq.r.align_tol_um, color="#c23a3a", lw=1, ls="--")
        ax[0].set(title="Alignment residual", xlabel="iteration", ylabel="|Δ| (µm)", yscale="log")
        ax[0].legend(fontsize=8)
    if "force" in twin.traces:
        t, F = twin.traces["force"]
        ax[1].plot(t, F, color="#6a4cff")
        ax[1].axhline(seq.r.bond_force_N, color="#888", lw=1, ls="--")
        ax[1].set(title="Bond force (VCM PI)", xlabel="t from contact (s)", ylabel="F (N)", xlim=(-0.2, 1.6))
    if "anneal" in twin.traces:
        t, T, r = twin.traces["anneal"]
        ax[2].plot(t, r, color="#888", lw=1, ls="--", label="reference")
        ax[2].plot(t, T, color="#b8672f", label="oven")
        ax[2].set(title="Batch oven temperature (tool C)", xlabel="t (min)", ylabel="T (°C)")
        ax[2].legend(fontsize=8)
    for a, key in zip(ax, ("align", "force", "anneal")):
        a.grid(alpha=.3)
        if key not in twin.traces:
            a.text(.5, .5, f"{key}: not reached", ha="center", va="center", transform=a.transAxes, color="#888")
            a.set_xticks([]); a.set_yticks([])
    fig.tight_layout()
    fig.savefig(out / "run_plots.png")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hbedu")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--recipe", default=None)
    r.add_argument("--fault", default="", help="comma separated: " + ",".join(FAULTS))
    r.add_argument("--out", default="out")
    r.add_argument("--seed", type=int, default=5)
    sub.add_parser("faults")
    a = ap.parse_args(argv)
    if a.cmd == "faults":
        for f in FAULT_TABLE.values():
            print(f"{f.code}  [{f.tool}] {f.title:<14} [{f.severity}]  {f.reaction}  /  {f.recovery}")
        return 0
    recipe = Recipe.load(a.recipe) if a.recipe else Recipe()
    inject = {s.strip() for s in a.fault.split(",") if s.strip()}
    twin = DigitalTwin(recipe, inject, seed=a.seed)
    seq = Sequencer(twin, recipe, on_event=lambda e: print(f"[{e.t:8.1f}s] {e.state:<12} {e.kind:<5} {e.msg}"))
    res = seq.run()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_log.json").write_text(json.dumps({"result": res, "events": [e.__dict__ for e in seq.events]},
                                                 ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    _plots(twin, seq, out)
    print("RESULT", json.dumps(res, ensure_ascii=False, default=float))
    return 0 if res.get("status") in ("PASS", "PARTIAL") else 2


if __name__ == "__main__":
    sys.exit(main())
