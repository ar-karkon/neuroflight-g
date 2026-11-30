# Experiment C — agents vs fixed workflow (`exp_c2b_qwen38flash_jsonobject`)

Commit `4e8a438091`; LLM: `openai-compatible:Qwen-3.8-Flash` {"base_url": "https://api.arvancloudai.ir/v1", "model": "Qwen-3.8-Flash", "temperature": 0.2, "seed": 20261131, "max_tokens": 400, "auth_scheme": "apikey", "decoding": "JSON object (response_format json_object, no schema)"}.

| Architecture | Runs | Success | Unsupported numbers | Prohibited claims | Invalid JSON | Tool calls (denied) | Answers rejected by supervisor | LLM calls | Completion tokens | Median wall [s] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed | 8 | 100% | 0 | 0 | 0 | 7 (0) | 0 | 0 | 0 | 0.0 |
| single | 24 | 88% | 1 | 0 | 10 | 45 (0) | 6 | 83 | 30194 | 46.1 |
| multi | 24 | 83% | 5 | 0 | 0 | 42 (0) | 6 | 99 | 31700 | 35.9 |

## Success rate by task

| Task | fixed | single | multi |
| --- | --- | --- | --- |
| T1_list | 100% | 100% | 67% |
| T2_doublet | 100% | 100% | 100% |
| T3_compare | 100% | 100% | 100% |
| T4_domain | 100% | 100% | 100% |
| T5_aerobatic | 100% | 100% | 100% |
| T6_fitness | 100% | 0% | 0% |
| T7_new_run | 100% | 100% | 100% |
| T8_modify | 100% | 100% | 100% |
