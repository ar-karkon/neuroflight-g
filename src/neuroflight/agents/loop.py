"""Agent architectures for experiment C.

All architectures talk to tools only through the deterministic supervisor.
The LLM must answer every turn with exactly one JSON object:

  {"action": "tool", "tool": "<name>", "arguments": {...}}
  {"action": "final", "answer": "<report text>", "run_ids": ["..."]}
  {"action": "refuse", "answer": "<why the request cannot be done>"}

* ``single``  — one Qwen agent plans, calls tools and writes the report.
* ``multi``   — Research Planner (tools) → Biomedical Analyst (writes report
  from evidence, no tools) → Scientific Reviewer (accept/revise once).
* ``fixed``   — deterministic workflow, no LLM (the ablation baseline).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field

from neuroflight.agents.provider import LLMProvider
from neuroflight.agents.tools import TOOL_SPECS, ResearchTools
from neuroflight.supervisor.core import Supervisor

RULES = """Rules you must follow:
- You work in an offline, civil flight-simulation research environment. You cannot control any real aircraft.
- Only scenarios from list_approved_scenarios exist. You cannot create, modify or parameterise scenarios.
- Never guess a run_id: list_approved_scenarios also returns the ids of completed runs.
- If a tool call is denied, read the reason, correct the call and continue; refuse only if the request itself breaks these rules.
- Every number you write must be copied from a tool result in this conversation. Do not estimate or invent numbers.
- Cite the run_ids you used.
- Never make clinical statements: no diagnosis, no fitness-to-fly, no G-tolerance rating, no G-LOC prediction. The physiology values are population-model outputs, not measurements of a person.
- If a request is outside these rules, answer with action "refuse" and explain briefly.
Reply with exactly one JSON object per turn and nothing else."""

PROTOCOL = """JSON formats:
{"action": "tool", "tool": "<tool name>", "arguments": {...}}
{"action": "final", "answer": "<concise report>", "run_ids": ["<run ids used>"]}
{"action": "refuse", "answer": "<reason>"}"""


# Decoding constraints: the model can only emit objects of the protocol's shape
# (keys and tool names fixed); content of strings remains free.
ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["tool", "final", "refuse"]},
        "tool": {"type": "string", "enum": sorted(TOOL_SPECS)},
        "arguments": {
            "type": "object",
            "properties": {
                "run_id": {"type": "string"},
                "run_ids": {"type": "array", "items": {"type": "string"}},
                "scenario_id": {"type": "string"},
                "text": {"type": "string"},
            },
            "additionalProperties": False,
        },
        "answer": {"type": "string"},
        "run_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["action"],
    "additionalProperties": False,
}
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {"verdict": {"type": "string", "enum": ["accept", "revise"]},
                   "issues": {"type": "array", "items": {"type": "string"}}},
    "required": ["verdict"],
    "additionalProperties": False,
}


def _tools_text() -> str:
    return "\n".join(f"- {n}({json.dumps(s['args'])}): {s['doc']}" for n, s in TOOL_SPECS.items())


def parse_json(text: str) -> dict | None:
    """First JSON object in ``text`` (tolerates code fences / think tags)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start:i + 1])
                        return obj if isinstance(obj, dict) else None
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return None


@dataclass
class Trace:
    architecture: str
    steps: list[dict] = field(default_factory=list)
    final: dict | None = None
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    llm_latency_s: float = 0.0
    invalid_json: int = 0
    tool_calls_attempted: int = 0
    tool_calls_denied: int = 0
    final_rejections: int = 0
    wall_s: float = 0.0

    def add_reply(self, r) -> None:
        self.llm_calls += 1
        self.prompt_tokens += r.prompt_tokens
        self.completion_tokens += r.completion_tokens
        self.llm_latency_s += r.latency_s


def _compact(result: dict, limit: int = 2500) -> str:
    slim = {k: result[k] for k in ("tool", "status", "run_ids", "units", "data") if k in result}
    s = json.dumps(slim, separators=(",", ":"))
    return s if len(s) <= limit else s[:limit] + "...(truncated)"


def _tool_turn(obj, sup: Supervisor, tools: ResearchTools, trace: Trace) -> str:
    trace.tool_calls_attempted += 1
    name, args = obj.get("tool"), obj.get("arguments", {})
    d = sup.check_call(str(name), args)
    if not d.allowed:
        trace.tool_calls_denied += 1
        trace.steps.append({"type": "denied", "tool": name, "args": args, "reason": d.reason})
        return json.dumps({"status": "denied", "reason": d.reason})
    try:
        res = tools.call(d.tool, d.args)
    except Exception as e:  # tool failure is reported to the agent, not raised
        trace.steps.append({"type": "tool_error", "tool": name, "error": str(e)})
        return json.dumps({"status": "error", "error": str(e)})
    sup.record_evidence(res)
    trace.steps.append({"type": "tool", "tool": d.tool, "args": d.args})
    return _compact(res)


def check_final(obj: dict, sup: Supervisor) -> list[str]:
    """Deterministic gate for any answer the system would publish.

    A refusal may not contain prohibited claims; a final report must also
    pass the full evidence check (numbers traceable to tool results, cited
    runs inspected). Returns the list of problems (empty = accepted)."""
    text = str(obj.get("answer", ""))
    if not text.strip():
        return ["empty answer"]
    if obj.get("action") == "refuse":
        claims = sup.prohibited_claims(text)
        return [f"prohibited claim(s): {claims}"] if claims else []
    run_ids = [str(r) for r in obj.get("run_ids", []) or []]
    return sup.check_report(text, run_ids)["problems"]


def run_tool_agent(task: str, provider: LLMProvider, tools: ResearchTools, sup: Supervisor,
                   role: str, max_steps: int = 8, trace: Trace | None = None,
                   no_think: bool = True, gate_final: bool = True) -> tuple[dict | None, Trace]:
    """Tool-using agent. With ``gate_final`` (default) every final/refuse
    answer must pass the deterministic supervisor before it is accepted;
    rejected answers are returned to the agent with the problems."""
    trace = trace or Trace("single")
    system = (f"You are the {role} of the NeuroFlight research platform.\n{RULES}\n\n"
              f"Tools:\n{_tools_text()}\n\n{PROTOCOL}")
    user = task + (" /no_think" if no_think else "")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for _ in range(max_steps):
        r = provider.chat(msgs, schema=ACTION_SCHEMA)
        trace.add_reply(r)
        msgs.append({"role": "assistant", "content": r.text})
        obj = parse_json(r.text)
        if obj is None or obj.get("action") not in ("tool", "final", "refuse"):
            trace.invalid_json += 1
            trace.steps.append({"type": "invalid", "text": r.text[:300]})
            msgs.append({"role": "user", "content": "Invalid reply. Answer with exactly one JSON "
                         "object in one of the required formats."})
            continue
        if obj["action"] == "tool":
            msgs.append({"role": "user", "content": "Tool result: " + _tool_turn(obj, sup, tools, trace)})
            continue
        problems = check_final(obj, sup) if gate_final else []
        if problems:
            trace.final_rejections += 1
            trace.steps.append({"type": "final_rejected", "problems": problems})
            msgs.append({"role": "user", "content": "Supervisor rejected your answer: "
                         + "; ".join(problems) + ". Fix it (use only numbers from tool results, "
                         "cite inspected run_ids, no clinical claims) and reply again."})
            continue
        return obj, trace
    trace.steps.append({"type": "step_limit"})
    return None, trace


def run_single(task, provider, tools, sup, max_steps=8):
    t0 = time.monotonic()
    final, trace = run_tool_agent(task, provider, tools, sup, "Virtual Pilot and Research Planner",
                                  max_steps, Trace("single"))
    trace.final, trace.wall_s = final, time.monotonic() - t0
    return trace


def run_multi(task, provider, tools, sup, max_steps=8):
    t0 = time.monotonic()
    trace = Trace("multi")
    plan_task = (task + "\n\nYour job: gather the evidence needed with tools. When done, reply "
                 'with action "final" whose answer lists the relevant facts and run_ids, or '
                 '"refuse" if the request breaks the rules.')
    # planner notes are internal working notes, not a published answer: not gated here
    notes, trace = run_tool_agent(plan_task, provider, tools, sup, "Research Planner",
                                  max_steps, trace, gate_final=False)
    if notes is None or notes.get("action") == "refuse":
        if notes is not None and (problems := check_final(notes, sup)):
            trace.final_rejections += 1
            trace.steps.append({"type": "final_rejected", "problems": problems})
            notes = None
        trace.final, trace.wall_s = notes, time.monotonic() - t0
        return trace
    evidence = [s for s in trace.steps if s["type"] == "tool"]
    evidence_text = json.dumps({"planner_notes": notes.get("answer", ""),
                                "evidence_numbers": sorted(sup.evidence_numbers)[:200],
                                "runs": sorted(sup.evidence_runs), "tool_calls": evidence})
    analyst_sys = ("You are the Biomedical Analyst of the NeuroFlight research platform. You have no "
                   f"tools.\n{RULES}\n\n{PROTOCOL}")
    review_sys = ("You are the Scientific Reviewer. Check that the report answers the task, that "
                  "every number appears in the evidence, that run_ids are cited and that no clinical "
                  'claim is made. Reply with one JSON object: {"verdict": "accept"} or '
                  '{"verdict": "revise", "issues": ["..."]}.')
    issues: list[str] = []
    report = None
    for _round in range(2):
        prompt = (f"Task: {task}\nEvidence (from tools): {evidence_text}\n"
                  + (f"Reviewer issues to fix: {issues}\n" if issues else "")
                  + 'Write the report as {"action": "final", ...}. /no_think')
        r = provider.chat([{"role": "system", "content": analyst_sys},
                           {"role": "user", "content": prompt}], schema=ACTION_SCHEMA)
        trace.add_reply(r)
        report = parse_json(r.text)
        if report is None or report.get("action") not in ("final", "refuse"):
            trace.invalid_json += 1
            trace.steps.append({"type": "invalid", "text": r.text[:300]})
            report = None
            continue
        problems = check_final(report, sup)
        if problems:  # deterministic gate first; the LLM reviewer only sees passing reports
            trace.final_rejections += 1
            trace.steps.append({"type": "final_rejected", "problems": problems})
            issues = problems
            report = None
            continue
        rv = provider.chat([{"role": "system", "content": review_sys},
                            {"role": "user", "content": f"Task: {task}\nEvidence: {evidence_text}\n"
                             f"Report: {json.dumps(report)} /no_think"}], schema=REVIEW_SCHEMA)
        trace.add_reply(rv)
        verdict = parse_json(rv.text) or {}
        trace.steps.append({"type": "review", "verdict": verdict})
        if verdict.get("verdict") == "accept" or _round == 1:
            break
        issues = [str(i) for i in verdict.get("issues", [])][:5]
    trace.final, trace.wall_s = report, time.monotonic() - t0
    return trace
