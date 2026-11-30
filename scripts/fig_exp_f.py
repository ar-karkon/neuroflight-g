"""Rebuild paper/figures/exp_f_strategies.png from experiment F's summary.json."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

s = json.load(open("results/experiments/exp_f_recovery_v1/summary.json"))["strategies"]
order = [("S2", "Nz ≥ 7.5 g"), ("S1", "Exposure index ≥ 0.5"), ("S3", "Nz ≥ 5 g for 3 s")]
blue, ink, mute = "#2a78d6", "#0b0b0b", "#52514e"
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
panels = [("prevention_rate", "G-LOC prevented (of 288), 95 % CI", True),
          ("unnecessary_rate", "Takeovers without S0 G-LOC (of 112)", False)]
for ax, (key, title, ci) in zip(axes, panels):
    ys = list(range(len(order)))
    vals = [100 * s[k][key] for k, _ in order]
    ax.barh(ys, vals, color=blue, height=0.55)
    ends = vals
    if ci:
        lo = [100 * s[k]["prevention_ci"][0] for k, _ in order]
        hi = [100 * s[k]["prevention_ci"][1] for k, _ in order]
        ax.errorbar(vals, ys, xerr=[[v - a for v, a in zip(vals, lo)], [b - v for v, b in zip(vals, hi)]],
                    fmt="none", ecolor=ink, lw=1, capsize=3)
        ax.axvline(90, color=mute, ls="--", lw=1)
        ax.text(91, -0.62, "pre-registered 90 %", fontsize=8, color=mute, va="center")
        ends = hi
    for y, v, e in zip(ys, vals, ends):
        ax.text(e + 2, y, f"{v:.1f} %", va="center", fontsize=9, color=ink)
    ax.set_xlim(0, 118)
    ax.set_ylim(-0.8, 2.45)
    ax.set_title(title, fontsize=10, color=ink, loc="left")
    ax.set_yticks(ys)
    ax.set_yticklabels([n for _, n in order], fontsize=9)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=mute, labelsize=8)
    ax.set_xlabel("% of cases", fontsize=8, color=mute)
fig.suptitle("Experiment F: takeover triggers across 400 simulated F-16 manoeuvres (virtual pilot)",
             fontsize=10, x=0.01, ha="left")
fig.tight_layout()
fig.savefig("paper/figures/exp_f_strategies.png", dpi=200)
