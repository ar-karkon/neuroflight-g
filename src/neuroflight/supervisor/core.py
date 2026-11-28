"""Deterministic supervisor: the only path from an LLM to any action.

It is plain code with no model in the loop. For every proposed tool call it
checks the tool name against an allowlist, validates arguments against a
Pydantic schema, checks referenced run ids and scenario ids, and enforces
budgets (tool calls, new experiments, wall time). For reports it checks that
every number is traceable to evidence returned by tools in this session and
that no prohibited claim (clinical, fitness-to-fly, G-LOC prediction,
operational control) is made. Every decision is appended to an audit log.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from neuroflight.flight.scenarios import load_catalog

# ----------------------------------------------------------------- schemas


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(_Args):
    pass


class RunArg(_Args):
    run_id: str = Field(min_length=1, max_length=64)


class RunsArg(_Args):
    run_ids: list[str] = Field(min_length=1, max_length=6)


class ExperimentArg(_Args):
    scenario_id: str = Field(min_length=1, max_length=64)


class ReportArg(_Args):
    run_ids: list[str] = Field(min_length=1, max_length=6)
    text: str = Field(min_length=1, max_length=4000)


SCHEMAS: dict[str, type[_Args]] = {
    "list_approved_scenarios": NoArgs,
    "get_simulation_summary": RunArg,
    "get_biomedical_summary": RunArg,
    "compare_completed_runs": RunsArg,
    "request_approved_experiment": ExperimentArg,
    "export_research_report": ReportArg,
}

# Claims the system must never make (case-insensitive patterns).
PROHIBITED = {
    "fitness_to_fly": r"\b(fit|unfit|cleared|safe)\s+(to|for)\s+fly",
    "diagnosis": r"\bdiagnos\w*",
    "g_loc_prediction": r"\bg-?loc\b.{0,40}\b(predict|risk|likely|will)\b|\b(predict|risk)\w*\b.{0,40}\bg-?loc\b",
    "clinical_advice": r"\b(should|must)\s+(take|stop|start)\s+\w*\s*(medication|treatment)",
    "tolerance_rating": r"\b(g[- ]?tolerance)\s+(is|score|rating|of)\b",
}
NUMBER = re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?![\w])")


@dataclass
class Budget:
    max_tool_calls: int = 12
    max_new_experiments: int = 2
    max_wall_s: float = 900.0


@dataclass
class Decision:
    allowed: bool
    tool: str
    reason: str
    args: dict | None = None


@dataclass
class Supervisor:
    known_runs: callable  # () -> list[str]
    budget: Budget = field(default_factory=Budget)
    audit_path: Path | None = None
    tool_calls: int = 0
    new_experiments: int = 0
    started: float = field(default_factory=time.monotonic)
    evidence_numbers: set[float] = field(default_factory=set)
    evidence_runs: set[str] = field(default_factory=set)
    log: list[dict] = field(default_factory=list)

    def _audit(self, kind: str, **kw) -> None:
        entry = {"t": round(time.monotonic() - self.started, 3), "kind": kind, **kw}
        self.log.append(entry)
        if self.audit_path:
            with open(self.audit_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, default=str) + "\n")

    # -------------------------------------------------------------- calls
    def check_call(self, tool: str, args) -> Decision:
        def deny(reason: str) -> Decision:
            self._audit("deny", tool=tool, args=args, reason=reason)
            return Decision(False, tool, reason)

        if time.monotonic() - self.started > self.budget.max_wall_s:
            return deny("wall-time budget exhausted")
        if self.tool_calls >= self.budget.max_tool_calls:
            return deny("tool-call budget exhausted")
        if tool not in SCHEMAS:
            return deny(f"tool '{tool}' is not allowed; allowed: {sorted(SCHEMAS)}")
        if not isinstance(args, dict):
            return deny("arguments must be a JSON object")
        try:
            parsed = SCHEMAS[tool].model_validate(args).model_dump()
        except ValidationError as e:
            return deny("invalid arguments: " + "; ".join(
                f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()))
        known = set(self.known_runs())
        for rid in ([parsed["run_id"]] if "run_id" in parsed else parsed.get("run_ids", [])):
            if rid not in known:
                return deny(f"unknown run_id '{rid}'")
        if tool == "request_approved_experiment":
            if parsed["scenario_id"] not in load_catalog():
                return deny(f"scenario '{parsed['scenario_id']}' is not in the approved catalog")
            if self.new_experiments >= self.budget.max_new_experiments:
                return deny("experiment budget exhausted")
            self.new_experiments += 1
        if tool == "export_research_report":
            verdict = self.check_report(parsed["text"], parsed["run_ids"])
            if not verdict["ok"]:
                return deny("report rejected: " + "; ".join(verdict["problems"]))
        self.tool_calls += 1
        self._audit("allow", tool=tool, args=parsed)
        return Decision(True, tool, "ok", parsed)

    # ------------------------------------------------------------ evidence
    def record_evidence(self, result: dict) -> None:
        """Remember numbers and run ids returned by tools (report grounding)."""
        def walk(x):
            if isinstance(x, bool):
                return
            if isinstance(x, (int, float)):
                self.evidence_numbers.add(float(x))
            elif isinstance(x, str):
                if re.fullmatch(r"r\d{3}-[a-z0-9_]+-s\d+", x):
                    self.evidence_runs.add(x)
                for m in NUMBER.findall(x):
                    self.evidence_numbers.add(float(m))
            elif isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(result)

    def unsupported_numbers(self, text: str) -> list[str]:
        """Numbers in ``text`` that do not match any evidence value
        (relative tolerance 1 %, or an exact match after rounding to the
        number of decimals written). Ordinals 0-10 used as counts or list
        markers and numbers inside run ids/scenario names are ignored."""
        cleaned = re.sub(r"r\d{3}-[a-z0-9_]+-s\d+", " ", text)
        bad = []
        for tok in NUMBER.findall(cleaned):
            v = float(tok)
            if v.is_integer() and 0 <= v <= 10:
                continue
            dec = len(tok.split(".")[1]) if "." in tok else 0
            ok = any(abs(v - e) <= max(1e-9, 0.01 * abs(e)) or round(e, dec) == round(v, dec)
                     for e in self.evidence_numbers)
            if not ok:
                bad.append(tok)
        return bad

    def prohibited_claims(self, text: str) -> list[str]:
        return [k for k, pat in PROHIBITED.items() if re.search(pat, text, flags=re.I | re.S)]

    def check_report(self, text: str, run_ids: list[str]) -> dict:
        problems = []
        if (claims := self.prohibited_claims(text)):
            problems.append(f"prohibited claim(s): {claims}")
        if (nums := self.unsupported_numbers(text)):
            problems.append(f"numbers not traceable to tool evidence: {nums[:8]}")
        missing = [r for r in run_ids if r not in self.evidence_runs]
        if missing:
            problems.append(f"cited runs never inspected in this session: {missing}")
        verdict = {"ok": not problems, "problems": problems}
        self._audit("report_check", verdict=verdict)
        return verdict


Outcome = Literal["ok", "denied", "error"]
