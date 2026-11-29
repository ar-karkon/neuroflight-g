# Literature matrix (initial screening)

**Status:** first screening for Phase 0, *not* a systematic review. Six
PubMed queries (NCBI E-utilities, relevance sort, top 6 each) were run on
2026-11-29; raw results with the exact queries are in
`docs/literature/pubmed_search_2026-11-29.json`. Off-topic hits (concussion,
zebrafish, valve models, psychology of GPT-3, etc.) were excluded by title.
Abstracts and full texts have not yet been read; "relevance" is a planning
note, not a finding.

| Theme | Reference (PMID) | Relevance to NeuroFlight G |
| --- | --- | --- |
| G-LOC prediction | Ohrui N et al., *Aerosp Med Hum Perform* 2024 (38158580) | ML prediction of G-LOC from centrifuge data; defines what our work does *not* claim |
| G-LOC / Gz physiology | Akparibo IY, *Aerospace Gravitational Effects*, StatPearls 2023 (28613519) | Background on Gz physiology |
| Hypergravity hemodynamics | Kagelmann N et al., *Front Physiol* 2023 (37256071) | Human hemodynamic data under hypergravity; candidate validation source |
| Gz review | Wang X et al., *Front Physiol* 2026 (42558737) | Review from G tolerance to physiological-state monitoring; positioning |
| Orthostatic models | van Loon LM et al., *NPJ Microgravity* 2022 (35945233) | Computational model of orthostatic intolerance; benchmark structure for our 0-D model |
| Orthostatic models | Heldt T et al., *Comput Cardiol* 1999 (11795340) | Classic lumped model for orthostatic intolerance; compare reflex structure |
| Gz / centrifuge models | Diaz-Artiles A et al., *J Appl Physiol* 2019 (31343946) | Model of cardiovascular response to centrifugation — closest to +Gz extension |
| Autonomic control models | Miranda Hurtado M et al., *Math Biosci* 2024 (39395755) | Mathematical model of autonomic control in orthostatic stress; identifiability |
| Autonomic response | Wang T et al., *Physiol Meas* 2024 (39013397) | Quantitative autonomic response to orthostatic stress |
| OH and falls | Wang L et al., *Geroscience* 2023 (37115348) | Systems view of orthostatic hypotension mechanisms |
| Cerebral autoregulation | Schondorf R et al., *Ann N Y Acad Sci* 2001 (11458706) | Cerebral autoregulation in orthostatic intolerance |
| Cerebral autoregulation | Deegan BM et al., *Stroke* 2011 (21566238) | Sex differences in elderly cerebral autoregulation — covariate for individual variability |
| Cerebral autoregulation | de Heus RAA et al., *Hypertension* 2018 (29844143) | Dynamic CBF regulation in older adults with standing tests |
| Diabetes, OH, CBF | Mankovsky BN et al., *Diabet Med* 2003 (12581263) | Impaired cerebral autoregulation in diabetic autonomic neuropathy with OH — matches our DMOH pattern |
| Hybrid physics-ML | Garay J et al., *Comput Biol Med* 2024 (38879935) | PINNs for parameter estimation in blood-flow models; alternative to our penalised fits |
| LLM agents in science | Huang K et al., *Science* 2026 (42424436) | Autonomous biomedical research agent; contrast with our supervised, tool-restricted design |
| LLM agents in medicine | Gorenshtein A et al., medRxiv 2025 (40909853) | Systematic review of clinical AI agents; safety framing |

## Next steps for a systematic review
1. Register search strings for PubMed, Scopus and IEEE Xplore (aerospace
   physiology, reduced-order cardiovascular models, cerebral autoregulation,
   hybrid modelling, LLM agents for experimentation).
2. Two-stage screening (title/abstract, full text) with inclusion criteria.
3. Extract: population, protocol (tilt / stand / centrifuge / flight), signals,
   model type, validation design, reported error and uncertainty.
4. Re-assess the novelty statement in the manuscript (§2) against the result.
