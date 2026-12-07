# Bonus · qv-r70 · adapters/n21-lora-qv-r70

| run | contract | mode | pass^1 | pass^k | format | prompt tok/call | tok/solved | label |
|---|---|---|---|---|---|---|---|---|
| step3 · base-sql-few | sql | few | 0.28 | 0.17 | 0.67 | 471 | 1816 | live |
| step3 · base-tool-few | tool | few | 0.28 | 0.25 | 1.00 | 1917 | 14207 | live |
| step3 · base-tool-zero | tool | zero | 0.11 | 0.07 | 1.00 | 947 | 15714 | live |
| step3 · adapted-sql-few (adapter chính) | sql | few | 0.31 | 0.23 | 0.99 | 471 | 1668 | live |
| step3 · adapted-tool-zero (adapter chính) | tool | zero | 0.97 | 0.95 | 1.00 | 1054 | 3456 | live |
| qv-r70 · adapted-tool-zero | tool | zero | 0.94 | 0.90 | 1.00 | 1055 | 3573 | live |
| qv-r70 · adapted-sql-few | sql | few | 0.30 | 0.17 | 0.78 | 471 | 1703 | live |

```json
{
 "name": "qv-r70",
 "adapter": "adapters/n21-lora-qv-r70",
 "trained_contracts": [
  "tool"
 ],
 "k": 3,
 "temperature": 0.7,
 "batch": 8,
 "limit": null,
 "config": {
  "r": 70,
  "alpha": 32,
  "target_modules": [
   "q_proj",
   "v_proj"
  ],
  "lr": 0.0002,
  "epochs": 1.0,
  "effective_batch": 8
 },
 "rows": 1040,
 "train_wall_s": 655.8,
 "trainable_params": {
  "bonus": 10035200,
  "main": 10092544
 },
 "per_contract": {
  "sql": {
   "trained": false,
   "regression": {
    "base": 0.1667,
    "adapted": 0.1667,
    "delta": 0.0
   }
  },
  "tool": {
   "trained": true,
   "best_base_prompt": "few",
   "pass_k": {
    "base_best": 0.25,
    "adapted": 0.9
   },
   "tokens_per_solved": {
    "base_best": 14207,
    "adapted": 3573
   }
  }
 },
 "main_adapter_same_runs": {
  "adapted-tool-zero": {
   "pass_k": 0.95,
   "pass1": 0.9722
  },
  "adapted-sql-few": {
   "pass_k": 0.2333,
   "pass1": 0.3056
  }
 }
}
```
