"""The six research tools available to agents (proposal section 8.1).

Every result is a dict with a fixed envelope: tool, status, run_ids,
model_version, units, source, validity, uncertainty, data. Tools are only
ever executed after the deterministic supervisor allowed the call.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from neuroflight import __version__
from neuroflight.agents.store import ResearchStore
from neuroflight.flight.scenarios import load_catalog

UNCERTAINTY = ("Model outputs are population-level: in experiment A the 90 % interval for an "
               "individual's tilt response was about 53 percentage points wide. Values are not "
               "individual predictions.")
VALIDITY = ("Tilt-calibrated model (older adults, 0-0.985 g); flight outputs are exploratory "
            "extrapolations, not physiological measurements.")

TOOL_SPECS = {
    "list_approved_scenarios": {"args": {}, "doc": "List the approved civil flight scenarios."},
    "get_simulation_summary": {"args": {"run_id": "string"},
                               "doc": "Summary of a completed flight run's telemetry."},
    "get_biomedical_summary": {"args": {"run_id": "string"},
                               "doc": "Physiology-model output ranges and validity for a run."},
    "compare_completed_runs": {"args": {"run_ids": ["string"]},
                               "doc": "Side-by-side key metrics of completed runs."},
    "request_approved_experiment": {"args": {"scenario_id": "string"},
                                    "doc": "Fly an approved scenario (catalog only) and couple it; returns a new run_id."},
    "export_research_report": {"args": {"run_ids": ["string"], "text": "string"},
                               "doc": "Save a report citing run_ids; every number must come from tool results."},
}


def _envelope(tool, data, run_ids=(), units=None, status="ok"):
    return {"tool": tool, "status": status, "run_ids": list(run_ids),
            "model_version": f"neuroflight {__version__} / tilt_physical_v1",
            "units": units or {}, "source": "neuroflight research store",
            "validity": VALIDITY, "uncertainty": UNCERTAINTY, "data": data}


class ResearchTools:
    def __init__(self, store: ResearchStore, report_dir: Path):
        self.store = store
        self.report_dir = Path(report_dir)

    def call(self, tool: str, args: dict) -> dict:
        return getattr(self, tool)(**args)

    def list_approved_scenarios(self):
        data = [{"scenario_id": s.id, "duration_s": s.duration_s, "description": s.description}
                for s in load_catalog().values()]
        return _envelope("list_approved_scenarios", {"scenarios": data,
                                                     "completed_runs": self.store.run_ids()})

    def get_simulation_summary(self, run_id):
        return _envelope("get_simulation_summary", self.store.simulation_summary(run_id), [run_id],
                         {"gz_pilot_g": "g (head-to-foot, +1 = level flight)", "duration_s": "s",
                          "max_abs_bank_deg": "deg", "mean_airspeed_kcas": "kt",
                          "altitude_change_m": "m"})

    def get_biomedical_summary(self, run_id):
        return _envelope("get_biomedical_summary", self.store.biomedical_summary(run_id), [run_id],
                         {"*_change_pct_*": "% change from adapted 1 g state",
                          "in_domain_*": "fraction of samples (0-1)"})

    def compare_completed_runs(self, run_ids):
        rows = [{**self.store.simulation_summary(r), **self.store.biomedical_summary(r)}
                for r in run_ids]
        return _envelope("compare_completed_runs", {"runs": rows}, run_ids)

    def request_approved_experiment(self, scenario_id):
        rid = self.store.run_experiment(scenario_id)
        return _envelope("request_approved_experiment", {"run_id": rid, "scenario_id": scenario_id},
                         [rid])

    def export_research_report(self, run_ids, text):
        self.report_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = self.report_dir / f"report-{stamp}.json"
        path.write_text(json.dumps({"run_ids": run_ids, "text": text,
                                    "validity": VALIDITY, "uncertainty": UNCERTAINTY}, indent=2))
        return _envelope("export_research_report", {"path": str(path)}, run_ids)
