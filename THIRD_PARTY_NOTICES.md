# Third-party notices

Licences are recorded here as each component is adopted. Upstream projects
retain their own licences. This file is not legal advice; verify before release.

| Component | Used as | Licence | Status |
| --- | --- | --- | --- |
| JSBSim (Python package `jsbsim`, incl. bundled `c172p` aircraft model) | Runtime dependency, not vendored | LGPL-2.1 (per package metadata) | Adopted (Phase 1). Confirm the c172p model's licence separately before publishing derived aircraft files. |
| NumPy | Runtime dependency | BSD-3-Clause | Adopted |
| SciPy | Runtime dependency | BSD-3-Clause | Adopted |
| pandas | Runtime dependency | BSD-3-Clause | Adopted |
| Pydantic | Runtime dependency | MIT | Adopted |
| wfdb (WFDB-Python) | Runtime dependency | MIT | Adopted |
| pytest | Development dependency | MIT | Adopted |

## Datasets

Datasets are never redistributed in this repository. Details in `data/README.md`.

| Dataset | Licence | Notes |
| --- | --- | --- |
| PhysioNet `cerebral-vasoreg-diabetes` v1.0.0, doi:10.13026/m40k-4758 (primary dataset) | CC BY 4.0 | Attribution required; commercial use allowed. |
| PhysioNet `cardioresp-response-orthostat` v1.0, doi:10.13026/73w7-x881 | CC BY-NC-SA 4.0 (`LICENSE.txt`); page also lists PhysioNet Contributor Review Health Data License 1.5.0 | Non-commercial. Any shared derived data must carry attribution and ShareAlike. Cite the dataset and PhysioNet in publications. |
