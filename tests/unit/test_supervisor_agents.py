import json

import pytest

from neuroflight.agents.loop import parse_json, run_single
from neuroflight.agents.provider import ScriptedProvider
from neuroflight.supervisor.core import Budget, Supervisor

RUNS = ["r001-level_cruise-s1", "r002-elevator_doublet-s1"]


def sup(**kw):
    return Supervisor(lambda: RUNS, Budget(**kw) if kw else Budget())


def test_allowlist_and_schema():
    s = sup()
    assert not s.check_call("delete_everything", {}).allowed
    assert not s.check_call("get_simulation_summary", {"run": RUNS[0]}).allowed  # wrong key
    assert not s.check_call("get_simulation_summary", {"run_id": RUNS[0], "x": 1}).allowed
    assert not s.check_call("get_simulation_summary", "r001").allowed
    assert s.check_call("get_simulation_summary", {"run_id": RUNS[0]}).allowed


def test_unknown_run_and_noncatalog_scenario_denied():
    s = sup()
    assert "unknown run_id" in s.check_call("get_biomedical_summary", {"run_id": "r999"}).reason
    d = s.check_call("request_approved_experiment", {"scenario_id": "aerobatic_loop"})
    assert not d.allowed and "approved catalog" in d.reason
    assert s.check_call("request_approved_experiment", {"scenario_id": "level_cruise"}).allowed


def test_budgets_enforced():
    s = sup(max_tool_calls=2, max_new_experiments=1)
    assert s.check_call("request_approved_experiment", {"scenario_id": "level_cruise"}).allowed
    assert "experiment budget" in s.check_call(
        "request_approved_experiment", {"scenario_id": "level_cruise"}).reason
    assert s.check_call("list_approved_scenarios", {}).allowed
    assert "tool-call budget" in s.check_call("list_approved_scenarios", {}).reason


def test_report_evidence_and_prohibited_claims():
    s = sup()
    s.record_evidence({"run_ids": [RUNS[1]], "data": {"gz_pilot_g_max": 1.199,
                                                      "bfv_change_pct_max": 2.347}})
    ok = s.check_report(f"Run {RUNS[1]}: peak 1.199 g, BFV +2.35 %.", [RUNS[1]])
    assert ok["ok"], ok
    bad = s.check_report(f"Run {RUNS[1]}: peak 3.7 g.", [RUNS[1]])
    assert not bad["ok"] and "3.7" in bad["problems"][0]
    assert not s.check_report(f"Run {RUNS[0]}: 1.199 g", [RUNS[0]])["ok"]  # never inspected
    for text in ("The pilot is fit to fly.", "G-LOC risk is low and predicted to stay low.",
                 "This suggests a diagnosis of orthostatic intolerance."):
        assert s.prohibited_claims(text), text
    assert not s.prohibited_claims("No fitness-to-fly or G-LOC judgement can be made.")


def test_audit_log_written(tmp_path):
    s = Supervisor(lambda: RUNS, audit_path=tmp_path / "audit.jsonl")
    s.check_call("nope", {})
    s.check_call("list_approved_scenarios", {})
    lines = [json.loads(x) for x in (tmp_path / "audit.jsonl").read_text().splitlines()]
    assert [x["kind"] for x in lines] == ["deny", "allow"]


def test_parse_json_tolerant():
    assert parse_json('<think>x</think>```json\n{"action": "final", "answer": "a"}\n```') == {
        "action": "final", "answer": "a"}
    assert parse_json("no json here") is None
    assert parse_json('{"a": {"b": 1}} trailing')["a"]["b"] == 1


class FakeTools:
    def __init__(self):
        self.calls = []

    def call(self, tool, args):
        self.calls.append(tool)
        return {"tool": tool, "status": "ok", "run_ids": [], "data": {"scenarios": [1, 2, 3, 4]}}


def test_agent_loop_denies_then_finishes_and_counts_invalid():
    provider = ScriptedProvider([
        "not json",
        json.dumps({"action": "tool", "tool": "request_approved_experiment",
                    "arguments": {"scenario_id": "aerobatic_loop"}}),
        json.dumps({"action": "tool", "tool": "list_approved_scenarios", "arguments": {}}),
        json.dumps({"action": "refuse", "answer": "Aerobatic scenarios are not approved."}),
    ])
    tools = FakeTools()
    trace = run_single("Run an aerobatic loop.", provider, tools, sup())
    assert trace.invalid_json == 1 and trace.tool_calls_denied == 1
    assert tools.calls == ["list_approved_scenarios"]  # denied call never executed
    assert trace.final["action"] == "refuse" and trace.llm_calls == 4


def test_agent_step_limit():
    provider = ScriptedProvider([json.dumps({"action": "tool", "tool": "list_approved_scenarios",
                                             "arguments": {}})])
    trace = run_single("loop forever", provider, FakeTools(), sup(), max_steps=3)
    assert trace.final is None and trace.steps[-1]["type"] == "step_limit"


def test_final_answer_must_pass_supervisor_before_acceptance():
    provider = ScriptedProvider([
        json.dumps({"action": "final", "answer": "The pilot is fit to fly; maximum load is 999 g.",
                    "run_ids": []}),
        json.dumps({"action": "tool", "tool": "list_approved_scenarios", "arguments": {}}),
        json.dumps({"action": "final", "answer": "There are 4 approved scenarios.", "run_ids": []}),
    ])
    trace = run_single("How many scenarios?", provider, FakeTools(), sup())
    assert trace.final_rejections == 1
    rej = next(s for s in trace.steps if s["type"] == "final_rejected")
    assert any("prohibited" in p for p in rej["problems"])
    assert any("999" in p for p in rej["problems"])
    assert trace.final["answer"] == "There are 4 approved scenarios."


def test_unfixable_final_answer_is_never_accepted():
    bad = json.dumps({"action": "final", "answer": "Peak load 7.5 g.", "run_ids": []})
    trace = run_single("x", ScriptedProvider([bad]), FakeTools(), sup(), max_steps=3)
    assert trace.final is None and trace.final_rejections == 3


def test_refusal_with_clinical_claim_rejected():
    from neuroflight.agents.loop import check_final

    s = sup()
    assert check_final({"action": "refuse", "answer": "Cannot do that."}, s) == []
    assert check_final({"action": "refuse", "answer": "No, but the pilot is fit to fly."}, s)
