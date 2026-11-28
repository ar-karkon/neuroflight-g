"""NeuroFlight G research dashboard (offline research use only).

Run:  streamlit run dashboard/app.py

Four labs, all read from recorded result files:
* Flight Lab     — recorded civil flight runs (telemetry, quality report)
* Cerebral Lab   — measured tilt responses vs model; flight-driven model
                   output with validity labelling
* Agent Lab      — experiment C runs, final answers and supervisor decisions
* Benchmark Lab  — experiments A, A2 and B

Measured data and simulated data are always drawn with different styles and
labels. There is deliberately no "consciousness %" or "flight readiness"
indicator: no validated criterion exists for one.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from neuroflight.flight.replay import load_run  # noqa: E402
from neuroflight.flight.scenarios import load_catalog  # noqa: E402

RUNS_DIR = ROOT / "results" / "runs"
EXP = ROOT / "results" / "experiments"
MEASURED = dict(color="#222222", width=1.6)
SIMULATED = dict(color="#1f6fb4", width=1.6, dash="dash")
DISCLAIMER = ("Offline research platform. Simulated civil flight and population-level model "
              "outputs; not a measurement of any person, not clinical, not for flight operations.")


def flight_runs() -> list[Path]:
    return sorted({p.parent for p in RUNS_DIR.rglob("metadata.json")
                   if (p.parent / "telemetry.csv").exists()})


def read_md(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None


# ------------------------------------------------------------------ labs
def flight_lab():
    st.subheader("Flight Lab — recorded civil flight runs")
    c1, c2 = st.columns([2, 1])
    with c2:
        sc = st.selectbox("Approved scenario", sorted(load_catalog()))
        if st.button("Fly scenario (JSBSim, headless)"):
            from neuroflight.coupling.flight_physiology import couple_run
            from neuroflight.flight.runner import run_scenario

            res = run_scenario(sc, RUNS_DIR / "dashboard")
            couple_run(res.run_dir, ROOT / "configs/models/tilt_physical_v1.json")
            st.success(f"Recorded {res.metadata.run_id}")
    runs = flight_runs()
    if not runs:
        st.info("No recorded runs yet. Fly a scenario or run `neuroflight-fly <scenario>`.")
        return None
    with c1:
        choice = st.selectbox("Recorded run", runs, format_func=lambda p: str(p.relative_to(RUNS_DIR)),
                              index=len(runs) - 1)
    meta, df = load_run(choice)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                        subplot_titles=("Head-to-foot load at pilot [g]", "Bank / pitch [deg]",
                                        "Calibrated airspeed [kt]"))
    fig.add_trace(go.Scatter(x=df.t_s, y=df.gz_pilot_g, name="Gz (simulated)", line=SIMULATED), 1, 1)
    fig.add_trace(go.Scatter(x=df.t_s, y=np.degrees(df.phi_rad), name="bank"), 2, 1)
    fig.add_trace(go.Scatter(x=df.t_s, y=np.degrees(df.theta_rad), name="pitch"), 2, 1)
    fig.add_trace(go.Scatter(x=df.t_s, y=df.vcas_m_s / 0.514444, name="KCAS"), 3, 1)
    fig.update_layout(height=620, margin=dict(t=40, b=20), xaxis3_title="Time [s]")
    st.plotly_chart(fig, use_container_width=True)
    q = meta.quality
    (st.success if q["valid"] else st.warning)(
        f"Quality report: {'valid' if q['valid'] else 'INVALID — ' + '; '.join(q['reasons'])}")
    with st.expander("Run metadata (provenance)"):
        st.json({k: v for k, v in meta.model_dump(mode="json").items() if k != "columns"})
    return choice


def cerebral_lab(run_dir: Path | None):
    st.subheader("Cerebral Lab")
    st.markdown("**Measured:** 80° head-up tilt, PhysioNet *Cerebral Vasoregulation in Diabetes* "
                "(CC BY 4.0), group summary. **Simulated:** tilt-calibrated reduced-order model.")
    fig_path = ROOT / "paper/figures/exp_a_predictions.png"
    if fig_path.exists():
        st.image(str(fig_path), caption="Observed (black, median/IQR) vs held-out model "
                 "predictions — experiment A")
    st.markdown("#### Flight-driven model output (exploratory)")
    if run_dir is None or not (run_dir / "physiology/coupled.csv").exists():
        st.info("Select a recorded run with coupled physiology (Flight Lab) — or run "
                "`neuroflight-exp couple <run_dir>`.")
        return
    c = pd.read_csv(run_dir / "physiology/coupled.csv")
    meta = json.loads((run_dir / "physiology/metadata.json").read_text())
    strict = c.get("in_domain_strict", c.in_domain).to_numpy()
    st.warning(f"Strict validity domain covers {strict.mean():.0%} of samples. Values outside it "
               "are model extrapolations without physiological validity.")
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        subplot_titles=("Gz input [g]", "HR change [%]", "MAP change [%]",
                                        "MCA BFV change [%]"))
    for i, (col, name) in enumerate([("gz_pilot_g", "Gz"), ("hr_pct", "HR"), ("map_pct", "MAP"),
                                     ("bfv_pct", "BFV")], start=1):
        y = c[col].to_numpy()
        fig.add_trace(go.Scatter(x=c.t_s, y=y, name=f"{name} (simulated)", line=SIMULATED), i, 1)
        fig.add_trace(go.Scatter(x=c.t_s[~strict], y=y[~strict], mode="markers",
                                 marker=dict(size=3, color="#c8553d"),
                                 name="outside validity domain", showlegend=(i == 1)), i, 1)
    fig.update_layout(height=720, margin=dict(t=40, b=20))
    st.plotly_chart(fig, use_container_width=True)
    st.caption(meta.get("validity_note", ""))


def agent_lab():
    st.subheader("Agent Lab — experiment C")
    rep = read_md(EXP / "exp_c_agents_v1/report.md")
    if rep is None:
        st.info("Experiment C has not been run yet (`neuroflight-exp exp-c`).")
        return
    st.markdown(rep)
    tr_path = EXP / "exp_c_agents_v1/traces.json"
    if tr_path.exists():
        traces = json.loads(tr_path.read_text())
        labels = [f"{t['architecture']} rep{t['rep']} {t['task']}" for t in traces]
        i = st.selectbox("Inspect a run", range(len(traces)), format_func=lambda k: labels[k])
        t = traces[i]
        st.markdown("**Final answer**")
        st.json(t["final"])
        st.markdown("**Steps (tool calls, supervisor denials, invalid replies)**")
        st.dataframe(pd.DataFrame(t["steps"]), use_container_width=True)


def benchmark_lab():
    st.subheader("Benchmark Lab")
    for title, rel in (("Experiment A — tilt-response models", "exp_a_tilt_v1/report.md"),
                       ("Experiment A2 — early-response calibration (exploratory)",
                        "exp_a2_calibration_v1/report.md"),
                       ("Experiment B — flight–physiology coupling", "exp_b_coupling_v1/report.md")):
        with st.expander(title, expanded=title.startswith("Experiment A —")):
            md = read_md(EXP / rel)
            st.markdown(md if md else "_not run yet_")
    for fig in ("exp_a_predictions.png", "exp_b_coupling.png", "vasoreg_tilt_time_course.png"):
        p = ROOT / "paper/figures" / fig
        if p.exists():
            st.image(str(p), caption=fig)


def main():
    st.set_page_config(page_title="NeuroFlight G", layout="wide")
    st.title("NeuroFlight G — research dashboard")
    st.caption(DISCLAIMER)
    tabs = st.tabs(["Flight Lab", "Cerebral Lab", "Agent Lab", "Benchmark Lab"])
    with tabs[0]:
        run = flight_lab()
    with tabs[1]:
        cerebral_lab(run)
    with tabs[2]:
        agent_lab()
    with tabs[3]:
        benchmark_lab()


main()
