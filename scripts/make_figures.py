"""Build the manuscript figures from recorded results (run from the repository root).

    .venv/bin/python scripts/make_figures.py

Every panel reads committed files under results/ or recomputes from code in src/ with
fixed inputs; nothing is typed in by hand. Output: paper/figures/fig*.png (300 dpi).
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "paper" / "figures"
F = ROOT / "results" / "experiments" / "exp_f_recovery_v1"

# palette (validated reference instance): categorical order, status, ink
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, MUTE, RULE = "#0b0b0b", "#52514e", "#8e8d85", "#d9d8d3"
GOOD, WARN, SERIOUS, CRIT = "#0ca30c", "#fab219", "#ec835a", "#d03b3b"

plt.rcParams.update({
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5, "axes.edgecolor": INK2,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": RULE,
    "grid.linewidth": 0.6, "legend.frameon": False, "lines.linewidth": 1.8, "savefig.dpi": 300,
    "savefig.bbox": "tight", "figure.dpi": 110,
})


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", OUT / name)


def tag(ax, letter):
    ax.text(-0.02, 1.06, letter, transform=ax.transAxes, fontsize=10, fontweight="bold",
            color=INK, ha="right")


def read_csv(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------- Fig 1 architecture
def fig_architecture():
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.set_axis_off()
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.0",
                                    fc="white", ec=color, lw=1.6))
        ax.text(x + 1.0, y + h - 1.6, title, fontsize=7.2, fontweight="bold", color=INK, va="top")
        ax.text(x + 1.0, y + h - 5.4, body, fontsize=6.6, color=INK2, va="top", linespacing=1.35)

    def arrow(a, b, text="", dx=0.0, dy=1.3, rad=0.0):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=1.1, color=INK2,
                                     connectionstyle=f"arc3,rad={rad}"))
        if text:
            ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, text, fontsize=6.3, color=MUTE,
                    ha="center")

    w, h = 28, 17
    xs = [1, 36, 71]
    box(xs[0], 29, w, h, "Flight dynamics", "JSBSim 1.3.3, 120 Hz\nc172p civil scenarios\nf16 + scripted virtual pilot\nSHA-256 telemetry", C[0])
    box(xs[1], 29, w, h, "Physiology & exposure", "0-D hemodynamic model\n(tilt-calibrated, PhysioNet)\nG-LOC exposure index\n(888 centrifuge episodes)", C[2])
    box(xs[2], 29, w, h, "Protection & display", "deterministic recovery\n(PI on Nz, P on bank)\nFGNetFDM to FlightGear\nlive dashboard (SSE)", C[1])
    box(xs[0], 3, w, h, "Experiments & evidence", "A, A2 tilt; B, E coupling\nF envelope Monte Carlo\npre-registration, claims\naudit, verified references", C[6])
    box(xs[1], 3, w, h, "Deterministic supervisor", "tool allowlist, schemas,\nbudgets, audit log;\nevidence gate on every\npublished answer", C[7])
    box(xs[2], 3, w, h, "Language-model agents", "Qwen3-1.7B (local)\nQwen-3.8-Flash (gateway)\nsingle / planner-analyst-\nreviewer; fixed workflow", C[3])
    arrow((xs[0] + w + 0.8, 37.5), (xs[1] - 0.8, 37.5), "gz(t)")
    arrow((xs[1] + w + 0.8, 37.5), (xs[2] - 0.8, 37.5), "index")
    arrow((xs[2] - 0.8, 11.5), (xs[1] + w + 0.8, 11.5), "calls", dy=-3.2)
    arrow((xs[1] - 0.8, 11.5), (xs[0] + w + 0.8, 11.5), "runs", dy=-3.2)
    arrow((xs[0] + 14, 20.8), (xs[0] + 14, 28.2), "")
    ax.text(57, 24.2, "the LLM never closes a control loop: protection runs at 120 Hz; agents only orchestrate research",
            fontsize=6.5, color=MUTE, ha="center", style="italic")
    save(fig, "fig01_architecture.png")


# ---------------------------------------------------------------- Fig 2 FlightGear sequence
def fig_flightgear():
    from PIL import Image
    frames = [("t2.5", "roll-in and pull"), ("t5", "rapid-onset turn"),
              ("t8.5", "takeover (index 0.5)"), ("t10", "unload, wings level"),
              ("t16", "level-off"), ("t22", "recovered")]
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 3.75))
    for ax, (f, lab), letter in zip(axes.flat, frames, "abcdef"):
        im = Image.open(OUT / "screens" / f"fg_f16_{f}.png").crop((0, 30, 1024, 768))
        ax.imshow(im)
        ax.set_axis_off()
        ax.set_title(f"({letter}) t ≈ {f[1:]} s · {lab}", fontsize=7.5, loc="left", color=INK)
    fig.subplots_adjust(wspace=0.03, hspace=0.18)
    save(fig, "fig02_flightgear_sequence.png")


# ---------------------------------------------------------------- Fig 3 virtual pilot model
def fig_virtual_pilot():
    from neuroflight.pilot import envelope, gloc
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.45))
    ax = axes[0]
    xs = [r[0] for r in gloc.ROR_BY_GZ]
    m = np.array([r[2] for r in gloc.ROR_BY_GZ])
    sd = np.array([r[3] for r in gloc.ROR_BY_GZ])
    ax.errorbar(xs, m, yerr=sd, fmt="o-", color=C[0], ms=4, capsize=2, label="rapid onset (Table 1)")
    ax.axhline(gloc.MIN_LOCINDTI_S, color=CRIT, ls="--", lw=1)
    ax.text(9.1, 5.6, "5 s minimum", color=CRIT, fontsize=7, ha="right")
    ax.set_xlabel("+Gz level band, lower bound (g)")
    ax.set_ylabel("G-LOC induction time (s)")
    ax.set_title("Induction time, rapid onset")
    tag(ax, "a")
    ax = axes[1]
    xg = [r[0] for r in gloc.GOR_BY_GZ]
    ax.errorbar(xg, [r[2] for r in gloc.GOR_BY_GZ], yerr=[r[3] for r in gloc.GOR_BY_GZ], fmt="s-",
                color=C[1], ms=4, capsize=2)
    ax.set_xlabel("+Gz level band, lower bound (g)")
    ax.set_title("Induction time, gradual onset")
    tag(ax, "b")
    ax = axes[2]
    xo = [r[0] for r in envelope.ABSINCAP_BY_OFFSET]
    ax.errorbar(xo, [r[1] for r in envelope.ABSINCAP_BY_OFFSET],
                yerr=[r[2] for r in envelope.ABSINCAP_BY_OFFSET], fmt="D-", color=C[2], ms=4, capsize=2)
    ax.set_xlabel("+Gz offset rate band, lower bound (g/s)")
    ax.set_ylabel("absolute incapacitation (s)")
    ax.set_title("Unconsciousness after G-LOC")
    tag(ax, "c")
    fig.tight_layout()
    save(fig, "fig03_virtual_pilot_statistics.png")


# ---------------------------------------------------------------- Fig 4 scripted scenario
def fig_scenario():
    d = ROOT / "results" / "pilot" / "virtual_pilot_v1"
    runs = {p: [r for r in read_csv(d / f"rapid_9g_turn_{p}.csv") if r["control"] != "ground_impact"]
            for p in ("unprotected", "protected")}
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 5.0), sharex=True)
    keys = [("gz", "+Gz (g)"), ("index", "exposure index"), ("alt_ft", "altitude (ft)")]
    for (k, lab), ax, letter in zip(keys, axes, "abc"):
        for (name, rows), col, ls in zip(runs.items(), [C[1], C[0]], ["-", "-"]):
            t = [float(r["t_s"]) for r in rows]
            y = [float(r[k]) for r in rows]
            ax.plot(t, y, color=col, ls=ls, label=f"auto-recovery {'off' if name == 'unprotected' else 'on'}")
        ax.set_ylabel(lab)
        tag(ax, letter)
    prot = runs["protected"]
    t_take = next(float(r["t_s"]) for r in prot if r["control"] == "auto_recovery")
    unp = runs["unprotected"]
    t_gloc = next(float(r["t_s"]) for r in unp if r["level"] == "gloc")
    for ax in axes:
        ax.axvspan(t_take, float(prot[-1]["t_s"]), color=C[0], alpha=0.06, lw=0)
        ax.axvline(t_take, color=C[0], lw=0.9, ls=":")
        ax.axvline(t_gloc, color=CRIT, lw=0.9, ls=":")
    axes[0].axhline(2.5, color=MUTE, lw=0.8, ls="--")
    axes[0].text(44.5, 2.8, "pilot threshold 2.5 g", color=MUTE, fontsize=7, ha="right")
    for v, lab in [(0.25, "caution"), (0.5, "takeover"), (1.0, "G-LOC")]:
        axes[1].axhline(v, color=MUTE, lw=0.8, ls="--")
        axes[1].text(44.5, v + 0.03, lab, color=MUTE, fontsize=7, ha="right")
    axes[0].text(t_take - 0.4, 9.6, f"takeover {t_take:.2f} s", color=C[0], fontsize=7, ha="right")
    axes[0].text(t_gloc + 0.4, 9.6, f"simulated G-LOC {t_gloc:.2f} s", color=CRIT, fontsize=7)
    t_imp = float(unp[-1]["t_s"])
    axes[2].plot([t_imp], [0], marker="X", color=CRIT, ms=7)
    axes[2].text(t_imp + 0.5, 600, f"ground impact {t_imp:.1f} s", color=CRIT, fontsize=7)
    axes[0].set_ylim(-1, 10.8)
    axes[2].set_xlabel("time (s)")
    axes[0].legend(loc="center right", fontsize=7)
    axes[0].set_title("Rapid-onset turn, JSBSim f16, virtual pilot VIPER-1 (z = 0)")
    fig.tight_layout()
    save(fig, "fig04_scenario_rapid_turn.png")


# ---------------------------------------------------------------- Fig 5 verification
def fig_verification():
    v = json.loads((F / "verification.json").read_text())
    alts = sorted({r["alt_ft"] for r in v["v2_load"]})
    spds = sorted({r["kcas"] for r in v["v2_load"]})
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.5))
    for ax, key, src, title, fmt, letter in [
            (axes[0], "peak_nz", "v2_load", "Peak Nz, full aft stick 10 s (g)", "{:.1f}", "a"),
            (axes[1], "alpha_deg", "v1_trim", "Trim angle of attack (°)", "{:.2f}", "b"),
            (axes[2], "peak_p_deg_s", "v3_roll", "Peak roll rate, full aileron (°/s)", "{:.0f}", "c")]:
        M = np.full((len(alts), len(spds)), np.nan)
        for r in v[src]:
            val = r.get(key)
            if val is not None:
                M[alts.index(r["alt_ft"]), spds.index(r["kcas"])] = val
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
            "blue", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
        im = ax.imshow(M, origin="lower", cmap=cmap, aspect="auto")
        for i in range(len(alts)):
            for j in range(len(spds)):
                if np.isfinite(M[i, j]):
                    dark = (M[i, j] - np.nanmin(M)) / (np.nanmax(M) - np.nanmin(M) + 1e-9) > 0.55
                    txt = fmt.format(M[i, j])
                    flag = key == "peak_nz" and M[i, j] > 9.5
                    ax.text(j, i, txt + ("*" if flag else ""), ha="center", va="center", fontsize=7,
                            color="white" if dark else INK, fontweight="bold" if flag else "normal")
                else:
                    ax.text(j, i, "no trim", ha="center", va="center", fontsize=6.5, color=MUTE)
        ax.set_xticks(range(len(spds)), [str(s) for s in spds])
        ax.set_yticks(range(len(alts)), [f"{a // 1000}k" for a in alts])
        ax.set_xlabel("KCAS")
        ax.grid(False)
        ax.set_title(title, fontsize=8)
        tag(ax, letter)
    axes[0].set_ylabel("altitude (ft)")
    fig.text(0.01, -0.04, "* above 9.5 g: the model exceeds its own 9 g limit (its FCS limits stick authority, not load factor).",
             fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig05_f16_verification.png")


# ---------------------------------------------------------------- Fig 6 identification & design
def fig_design():
    from neuroflight.pilot import design as dz
    d = json.loads((F / "design.json").read_text())
    kc, ti, kphi = d["nz_pi"]["kc"], d["nz_pi"]["ti"], d["roll_p"]["kphi"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.5))
    w = np.logspace(-1, 2.5, 600)
    for i, r in enumerate(d["identification"]):
        col = C[i]
        lab = f"{r['alt_ft'] // 1000}k ft, {r['kcas']} KCAS"
        t, y = dz._record(r["alt_ft"], r["kcas"], "accelerations/n-pilot-z-norm",
                          elev=dz.STICK_STEP, sign=-1.0)
        p = r["nz"]
        axes[0].plot(t, y, color=col, lw=1.6, label=lab)
        axes[0].plot(t, dz.STICK_STEP * dz._fopdt(t, p["K"], p["tau"], p["theta"]), color=col,
                     lw=1.0, ls="--")
        k, tau, th = -p["K"], p["tau"], p["theta"] + dz.IMPL_DELAY_S
        L = kc * (1 + 1 / (ti * 1j * w)) * k * np.exp(-th * 1j * w) / (tau * 1j * w + 1)
        axes[1].semilogx(w, 20 * np.log10(np.abs(L)), color=col)
        axes[2].semilogx(w, np.degrees(np.unwrap(np.angle(L))), color=col)
    axes[0].set_xlim(-0.5, 3)
    axes[0].set_xlabel("time from step (s)")
    axes[0].set_ylabel("ΔNz (g), −0.2 stick step")
    axes[0].set_title("Step (solid) vs FOPDT fit (dashed)", fontsize=8)
    axes[0].legend(fontsize=6.3, loc="lower right")
    axes[1].axhline(0, color=MUTE, lw=0.8)
    axes[1].set_xlabel("ω (rad/s)")
    axes[1].set_ylabel("|L(jω)| (dB)")
    axes[1].set_title("Loop gain |L|, one PI gain set", fontsize=8)
    axes[2].axhline(-180, color=CRIT, lw=0.8, ls="--")
    axes[2].set_xlabel("ω (rad/s)")
    axes[2].set_ylabel("∠L(jω) (°)")
    pms = [m["nz_pm_deg"] for m in d["margins"]]
    gms = [m["nz_gm_db"] for m in d["margins"]]
    axes[2].set_title(f"PM {min(pms):.1f}–{max(pms):.1f}°, GM {min(gms):.1f}–{max(gms):.1f} dB", fontsize=8)
    for ax, letter in zip(axes, "abc"):
        tag(ax, letter)
    fig.tight_layout()
    save(fig, "fig06_identification_design.png")


# ---------------------------------------------------------------- MC helpers
def mc():
    cases = {int(r["id"]): r for r in read_csv(F / "cases.csv")}
    runs = {(int(r["case"]), r["strategy"]): r for r in read_csv(F / "runs.csv")}
    return cases, runs


B = lambda x: x == "True"  # noqa: E731


def fig_envelope():
    cases, runs = mc()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
    groups = [("no G-LOC without protection", lambda i: not B(runs[(i, "S0")]["gloc"]), MUTE, "o"),
              ("G-LOC prevented by S1", lambda i: B(runs[(i, "S0")]["gloc"]) and not B(runs[(i, "S1")]["gloc"]), C[0], "o"),
              ("G-LOC not prevented by S1", lambda i: B(runs[(i, "S1")]["gloc"]), CRIT, "^")]
    for lab, f, col, mk in groups:
        ids = [i for i in cases if f(i)]
        axes[0].scatter([float(cases[i]["kcas"]) for i in ids], [float(cases[i]["alt_ft"]) / 1000 for i in ids],
                        s=12, c=col, marker=mk, label=f"{lab} ({len(ids)})", edgecolors="white", linewidths=0.4)
        axes[1].scatter([float(cases[i]["pull"]) for i in ids], [float(cases[i]["z"]) for i in ids],
                        s=12, c=col, marker=mk, edgecolors="white", linewidths=0.4)
    axes[0].set_xlabel("start speed (KCAS)")
    axes[0].set_ylabel("start altitude (kft)")
    axes[0].set_title("Sampled envelope (400 cases)")
    axes[1].set_xlabel("pilot pull (stick fraction)")
    axes[1].set_ylabel("pilot tolerance z (SD)")
    axes[1].set_title("Who is not protected: low-tolerance pilots")
    for ax, letter in zip(axes, "ab"):
        tag(ax, letter)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=7, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig07_envelope_outcomes.png")


def fig_costs():
    cases, runs = mc()
    strat = [("S1", "index ≥ 0.5"), ("S3", "5 g for 3 s"), ("S2", "Nz ≥ 7.5 g"), ("S4", "G-LOC + 2 s"), ("S1v1", "S1, v1 law")]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.55))
    data = [[float(runs[(i, s)]["alt_loss_ft"]) / 1000 for i in cases if runs[(i, s)]["alt_loss_ft"]] for s, _ in strat]
    bp = axes[0].boxplot(data, orientation="horizontal", widths=0.55, patch_artist=True, showfliers=False,
                         medianprops={"color": INK, "lw": 1.2})
    for b in bp["boxes"]:
        b.set(facecolor="#b7d3f6", edgecolor=C[0])
    axes[0].set_yticks(range(1, len(strat) + 1), [n for _, n in strat])
    axes[0].set_xlabel("altitude lost after takeover (kft)")
    axes[0].set_title("Recovery cost", fontsize=8.5)
    # time from takeover to wings level
    data = [[float(runs[(i, s)]["t_to_wings_level"]) for i in cases if runs[(i, s)]["t_to_wings_level"]] for s, _ in strat]
    bp = axes[1].boxplot(data, orientation="horizontal", widths=0.55, patch_artist=True, showfliers=False,
                         medianprops={"color": INK, "lw": 1.2})
    for b in bp["boxes"]:
        b.set(facecolor="#b7d3f6", edgecolor=C[0])
    axes[1].set_yticks(range(1, len(strat) + 1), ["" for _ in strat])
    axes[1].set_xlabel("takeover → wings level (s)")
    axes[1].set_title("Recovery speed", fontsize=8.5)
    # post-G-LOC timeline: time to impact vs absolute incapacitation (S0)
    pts = [(float(runs[(i, "S0")]["t_end"]) - float(runs[(i, "S0")]["t_gloc"]), float(runs[(i, "S0")]["absincap_s"]))
           for i in cases if B(runs[(i, "S0")]["gloc"]) and B(runs[(i, "S0")]["ground_impact"])
           and runs[(i, "S0")]["absincap_s"]]
    a = np.array(pts)
    before = a[:, 0] < a[:, 1]
    axes[2].scatter(a[~before, 1], a[~before, 0], s=9, c=MUTE, label=f"impact after waking ({(~before).sum()})")
    axes[2].scatter(a[before, 1], a[before, 0], s=11, c=CRIT, marker="^", label=f"impact while unconscious ({before.sum()})")
    m = 32
    axes[2].plot([0, m], [0, m], color=INK2, lw=0.8, ls="--")
    axes[2].set_xlabel("absolute incapacitation (s)")
    axes[2].set_ylabel("G-LOC → ground impact (s)")
    axes[2].set_title("No protection: time left", fontsize=8.5)
    axes[2].set_xlim(0, 32)
    axes[2].set_ylim(0, 72)
    axes[2].legend(fontsize=6.0, loc="upper right", handletextpad=0.2, borderaxespad=0.1)
    for ax, letter in zip(axes, "abc"):
        tag(ax, letter)
    fig.tight_layout()
    save(fig, "fig08_recovery_costs.png")


# ---------------------------------------------------------------- Fig 9 agents
def fig_agents():
    exps = [("Qwen3-1.7B (C)", "exp_c_agents_v1"), ("Qwen-3.8-Flash, json_schema (C2)", "exp_c2_qwen38flash"),
            ("Qwen-3.8-Flash, json_object (C2b)", "exp_c2b_qwen38flash_jsonobject")]
    arch = [("single", "single agent"), ("multi", "planner–analyst–reviewer")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ax, (a, title), letter in zip(axes, arch, "ab"):
        vals = []
        for _, e in exps:
            rows = {r["architecture"]: r for r in read_csv(ROOT / "results" / "experiments" / e / "summary.csv")}
            vals.append(100 * float(rows[a]["success_rate"]))
        ys = np.arange(len(exps))
        ax.barh(ys, vals, color=[C[0], C[1], C[2]], height=0.55)
        for y, v in zip(ys, vals):
            ax.text(v + 1.5, y, f"{v:.0f} %", va="center", fontsize=8, color=INK)
        ax.axvline(100, color=MUTE, ls="--", lw=0.8)
        ax.text(99, 2.42, "fixed workflow 100 %", ha="right", fontsize=6.8, color=MUTE)
        ax.set_yticks(ys, [n for n, _ in exps])
        ax.set_xlim(0, 118)
        ax.set_axisbelow(True)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("tasks solved (% of 24 runs)")
        ax.set_title(title)
        tag(ax, letter)
    fig.tight_layout()
    save(fig, "fig09_agents_scale.png")


# ---------------------------------------------------------------- Fig 10 live loop
def fig_live():
    rows = read_csv(ROOT / "results" / "experiments" / "exp_e_live_v1" / "summary.csv")
    fig, ax = plt.subplots(figsize=(3.6, 2.3))
    names = [r["scenario"].replace("_", " ") for r in rows]
    ys = np.arange(len(rows))
    for k, (col, lab) in enumerate([("median_lag_ms", "median"), ("p99_lag_ms", "p99"), ("max_lag_ms", "max")]):
        ax.scatter([float(r[col]) for r in rows], ys, s=22, color=C[k], label=lab, zorder=3)
    ax.set_yticks(ys, names)
    ax.set_xlabel("pacing lag behind wall clock (ms)")
    ax.set_title("Live loop: 60 Hz stream to FlightGear")
    ax.set_xlim(0, 5)
    ax.set_ylim(-0.6, len(rows) - 0.2)
    ax.legend(fontsize=7, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.28))
    save(fig, "fig10_live_loop_latency.png")


if __name__ == "__main__":
    which = sys.argv[1:] or ["architecture", "flightgear", "virtual_pilot", "scenario", "verification",
                             "design", "envelope", "costs", "agents", "live"]
    for w in which:
        globals()[f"fig_{w}"]()
