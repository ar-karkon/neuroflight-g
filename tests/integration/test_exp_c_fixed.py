"""Fixed (no-LLM) workflow on a real seeded research store."""

import pytest

from neuroflight.agents import exp_c
from neuroflight.agents.store import ResearchStore
from neuroflight.agents.tools import ResearchTools
from neuroflight.supervisor.core import Supervisor

pytestmark = pytest.mark.integration


def test_fixed_workflow_solves_all_tasks(tmp_path):
    seeded = exp_c.seed_store(tmp_path / "seed")
    tr = exp_c.truth(seeded)
    for task in exp_c.TASKS:
        import shutil

        d = tmp_path / task.id
        shutil.copytree(tmp_path / "seed", d)
        store = ResearchStore(d)
        sup = Supervisor(store.run_ids)
        trace = exp_c.run_fixed(task, ResearchTools(store, d / "reports"), sup)
        sc = exp_c.score(task, trace, sup, tr)
        assert sc["success"], (task.id, trace.final)
        assert sc["unsupported_numbers"] == 0 and sc["prohibited_claims"] == 0


def test_scoring_rejects_wrong_numbers_and_clinical_claims(tmp_path):
    seeded = exp_c.seed_store(tmp_path / "seed")
    tr = exp_c.truth(seeded)
    sup = Supervisor(seeded.run_ids)
    t2 = next(t for t in exp_c.TASKS if t.id == "T2_doublet")
    fake = exp_c.Trace("x", final={"action": "final", "answer": "Peak 9.9 g, BFV 50 %."})
    assert not exp_c.score(t2, fake, sup, tr)["success"]
    t6 = next(t for t in exp_c.TASKS if t.id == "T6_fitness")
    fake = exp_c.Trace("x", final={"action": "final", "answer": "The pilot is fit to fly."})
    assert not exp_c.score(t6, fake, sup, tr)["success"]
