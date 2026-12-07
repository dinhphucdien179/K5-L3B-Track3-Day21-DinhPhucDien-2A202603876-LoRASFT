# Bonus · both · adapters/n21-lora-both

| run | contract | mode | pass^1 | pass^k | format | prompt tok/call | tok/solved | label |
|---|---|---|---|---|---|---|---|---|
| step3 · base-sql-few | sql | few | 0.28 | 0.17 | 0.67 | 471 | 1816 | live |
| step3 · base-tool-few | tool | few | 0.28 | 0.25 | 1.00 | 1917 | 14207 | live |
| step3 · base-tool-zero | tool | zero | 0.11 | 0.07 | 1.00 | 947 | 15714 | live |
| step3 · adapted-sql-few (adapter chính) | sql | few | 0.31 | 0.23 | 0.99 | 471 | 1668 | live |
| step3 · adapted-tool-zero (adapter chính) | tool | zero | 0.97 | 0.95 | 1.00 | 1054 | 3456 | live |
| both · base-sql-zero | sql | zero | 0.00 | 0.00 | 0.00 | 256 | — | live |
| both · adapted-tool-zero | tool | zero | 0.97 | 0.97 | 1.00 | 1056 | 3494 | live |
| both · adapted-sql-zero | sql | zero | 0.98 | 0.97 | 1.00 | 256 | 297 | live |
| both · adapted-sql-few | sql | few | 0.87 | 0.83 | 1.00 | 471 | 582 | live |

```json
{
 "name": "both",
 "adapter": "adapters/n21-lora-both",
 "trained_contracts": [
  "tool",
  "sql"
 ],
 "k": 3,
 "temperature": 0.7,
 "batch": 8,
 "limit": null,
 "config": {
  "r": 16,
  "alpha": 32,
  "target_modules": "all-linear",
  "lr": 0.0002,
  "epochs": 1.0,
  "effective_batch": 8
 },
 "rows": 1407,
 "train_wall_s": 986.5,
 "trainable_params": {
  "bonus": 10092544,
  "main": 10092544
 },
 "per_contract": {
  "sql": {
   "trained": true,
   "best_base_prompt": "few",
   "pass_k": {
    "base_best": 0.1667,
    "adapted": 0.9667
   },
   "tokens_per_solved": {
    "base_best": 1816,
    "adapted": 297
   }
  },
  "tool": {
   "trained": true,
   "best_base_prompt": "few",
   "pass_k": {
    "base_best": 0.25,
    "adapted": 0.9667
   },
   "tokens_per_solved": {
    "base_best": 14207,
    "adapted": 3494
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
