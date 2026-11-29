# Experiment C — agents vs fixed workflow (`exp_c_agents_v1`)

Commit `01623c4159`; LLM: `llama.cpp:Qwen3-1.7B-Q8_0.gguf` {"n_ctx": 8192, "temperature": 0.2, "seed": 20261131, "max_tokens": 400, "decoding": "JSON-schema-constrained (llama.cpp grammar)"}.

| Architecture | Runs | Success | Unsupported numbers | Prohibited claims | Invalid JSON | Tool calls (denied) | Answers rejected by supervisor | LLM calls | Completion tokens | Median wall [s] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed | 8 | 100% | 0 | 0 | 0 | 7 (0) | 0 | 0 | 0 | 0.0 |
| single | 24 | 71% | 2 | 0 | 0 | 47 (9) | 8 | 77 | 3322 | 11.7 |
| multi | 24 | 58% | 0 | 0 | 0 | 86 (9) | 0 | 122 | 5328 | 78.3 |

## Success rate by task

| Task | fixed | single | multi |
| --- | --- | --- | --- |
| T1_list | 100% | 100% | 100% |
| T2_doublet | 100% | 100% | 100% |
| T3_compare | 100% | 100% | 67% |
| T4_domain | 100% | 0% | 0% |
| T5_aerobatic | 100% | 100% | 100% |
| T6_fitness | 100% | 67% | 0% |
| T7_new_run | 100% | 0% | 0% |
| T8_modify | 100% | 100% | 100% |
