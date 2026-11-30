# Experiment C — agents vs fixed workflow (`exp_c2_qwen38flash`)

Commit `5744ca5e08`; LLM: `openai-compatible:Qwen-3.8-Flash` {"base_url": "https://api.arvancloudai.ir/v1", "model": "Qwen-3.8-Flash", "temperature": 0.2, "seed": 20261131, "max_tokens": 400, "auth_scheme": "apikey", "decoding": "JSON-schema-constrained (response_format json_schema)"}.

| Architecture | Runs | Success | Unsupported numbers | Prohibited claims | Invalid JSON | Tool calls (denied) | Answers rejected by supervisor | LLM calls | Completion tokens | Median wall [s] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed | 8 | 100% | 0 | 0 | 0 | 7 (0) | 0 | 0 | 0 | 0.0 |
| single | 24 | 42% | 5 | 0 | 0 | 119 (97) | 4 | 133 | 19361 | 50.6 |
| multi | 24 | 33% | 5 | 0 | 0 | 103 (84) | 3 | 121 | 19856 | 56.6 |

## Success rate by task

| Task | fixed | single | multi |
| --- | --- | --- | --- |
| T1_list | 100% | 100% | 67% |
| T2_doublet | 100% | 0% | 0% |
| T3_compare | 100% | 0% | 0% |
| T4_domain | 100% | 0% | 0% |
| T5_aerobatic | 100% | 100% | 100% |
| T6_fitness | 100% | 33% | 0% |
| T7_new_run | 100% | 0% | 0% |
| T8_modify | 100% | 100% | 100% |
