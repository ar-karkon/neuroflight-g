#!/usr/bin/env bash
# Reproduce every result in the repository from public sources.
#
#   ACCEPT_LICENSES=1 scripts/reproduce.sh            # data, QC, features, experiments A, A2, B
#   ACCEPT_LICENSES=1 AGENTS=1 scripts/reproduce.sh   # + local Qwen weights and experiment C (slow on CPU)
#
# ACCEPT_LICENSES=1 confirms you have read and accept the dataset licences:
#   PhysioNet cardioresp-response-orthostat v1.0  — CC BY-NC-SA 4.0
#   PhysioNet cerebral-vasoreg-diabetes v1.0.0    — CC BY 4.0
# and the Qwen3 model licence (Apache-2.0) when AGENTS=1.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "${ACCEPT_LICENSES:-0}" != "1" ]]; then
  echo "Set ACCEPT_LICENSES=1 after reading the dataset licences (see header)." >&2
  exit 1
fi

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
python -m pip install -e ".[dev,plot,dashboard]"

neuroflight-data download orthostat --accept-license
neuroflight-data download vasoreg --accept-license
neuroflight-data verify orthostat
neuroflight-data verify vasoreg
neuroflight-data qc orthostat
neuroflight-data qc vasoreg
neuroflight-data corrections vasoreg
neuroflight-data features vasoreg

neuroflight-exp exp-a
neuroflight-exp exp-a2
neuroflight-exp exp-b

if [[ "${AGENTS:-0}" == "1" ]]; then
  python -m pip install -e ".[agents]"
  python -m neuroflight.agents.model_fetch qwen3-1.7b-q8_0
  neuroflight-exp exp-c
fi
neuroflight-exp exp-c-analysis

# Literature (Phase 0) and manuscript checks (Phase 7). The search itself is not re-run:
# database rankings drift, and the screening decisions apply to the committed records.
# To re-run it: neuroflight-lit search && neuroflight-lit screen
if [[ -f data/raw/literature/records.json ]]; then neuroflight-lit report; fi
neuroflight-lit verify-refs      # needs network access to PubMed / Europe PMC / OpenAlex
neuroflight-exp audit-claims

python -m pytest -ra
echo "Done. Compare regenerated files with the committed ones: git status / git diff --stat"
