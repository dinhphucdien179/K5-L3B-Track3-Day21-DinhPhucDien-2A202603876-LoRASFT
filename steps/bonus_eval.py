#!/usr/bin/env python3
"""Bonus · score an extra adapter WITHOUT re-running the base runs of step 3.

    python steps/bonus_eval.py --adapter adapters/n21-lora-both --name both \
        --runs tool:zero sql:zero sql:few --base-runs sql:zero          # adapter trained on tool + sql
    python steps/bonus_eval.py --adapter adapters/n21-lora-qv-r70 --name qv-r70 --runs tool:zero sql:few

Same measurement as steps/3_compare.py: same dev tasks (first --limit per contract), labkit.evaluate.run with the
same k / temperature / --batch, HFBackend with the same dtype rules. The base reference is read from the step-3
files results/base-<contract>-<mode>.json and must cover the SAME task IDs, k and temperature (asserted); base
runs step 3 never made (e.g. base·sql·zero once SQL is trained) are run here with --base-runs.

Writes ONLY results/bonus/<name>/ (or --out): {base,adapted}-<contract>-<mode>.json in the evaluate.save format,
a byte copy of the adapter's train_meta.json, compare.json and summary.md. The main results/*.json are never
written (verify.py only reads the top level of results/).
"""
import argparse
import gc
import json
import shutil
from pathlib import Path

from _common import ROOT, banner

from labkit import data, evaluate
from labkit.generate import HFBackend
from labkit.prompts import MODES

ap = argparse.ArgumentParser()
ap.add_argument("--adapter", required=True)
ap.add_argument("--name", required=True, help="results/bonus/<name>/")
ap.add_argument("--runs", nargs="+", required=True, help="adapted runs, contract:mode, e.g. tool:zero sql:few")
ap.add_argument("--base-runs", nargs="*", default=[], help="base runs step 3 did not make, e.g. sql:zero")
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--limit", type=int, help="first N dev tasks per contract: must equal the --limit of step 3")
ap.add_argument("--batch", type=int, default=16, help="must equal the --batch of step 3")
ap.add_argument("--label", default="live", choices=["live", "recorded"])
ap.add_argument("--main-adapter", default="adapters/n21-lora", help="the step-3 adapter, for trainable_params")
ap.add_argument("--out", help="output dir (default results/bonus/<name>)")
ap.add_argument("--allow-no-ref", action="store_true", help="dry run only: no step-3 results to check against")
a = ap.parse_args()


def parse(specs):
    out = []
    for s in specs:
        c, _, m = s.partition(":")
        if c not in ("tool", "sql") or m not in MODES:
            raise SystemExit(f"run '{s}': cần dạng contract:mode, contract ∈ tool|sql, mode ∈ {MODES}")
        out.append((c, m))
    return out


runs, base_runs = parse(a.runs), parse(a.base_runs)
adapter = ROOT / a.adapter
meta = json.loads((adapter / "train_meta.json").read_text(encoding="utf-8"))
trained = list(meta["config"]["contracts"])
out_dir = Path(a.out) if a.out else ROOT / "results" / "bonus" / a.name
out_dir.mkdir(parents=True, exist_ok=True)
R = ROOT / "results"

dev = [t for t in data.load_tasks() if t["split"] == "dev"]
pick = lambda c: [t for t in dev if t["contract"] == c][: a.limit] if a.limit else [t for t in dev if t["contract"] == c]
contracts = sorted({c for c, _ in runs + base_runs})

# ---- the step-3 base runs are the reference: same task IDs, same k, same temperature, or we stop -----------------
refs = {}
for c in contracts:
    ids = sorted(t["task_id"] for t in pick(c))
    files = sorted(R.glob(f"base-{c}-*.json"))
    if not files:
        if not a.allow_no_ref:
            raise SystemExit(f"thiếu results/base-{c}-*.json của bước 3: chạy bước 3 trước")
        print(f"⚠ --allow-no-ref: không có base-{c}-*.json để đối chiếu (chỉ dùng cho dry run)")
        continue
    for f in files:
        r = json.loads(f.read_text(encoding="utf-8"))
        bad = [k for k, want in (("task_ids", ids), ("k", a.k), ("temperature", a.temperature)) if r[k] != want]
        if bad:
            raise SystemExit(f"{f.name} lệch {bad} so với run này: dùng đúng --limit / --k / --temperature của bước 3")
        refs[r["name"]] = r


def save(res, name):
    """Same serialisation as labkit.evaluate.save, but into out_dir."""
    p = out_dir / f"{name}.json"
    p.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def free():
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass


new = []
if base_runs:
    base = HFBackend()
    for c, m in base_runs:
        banner(f"base · {c} · {m}")
        r = evaluate.run(base, pick(c), c, mode=m, k=a.k, temperature=a.temperature, batch_size=a.batch, label="live")
        r["name"] = f"base-{c}-{m}"
        r["batch"] = a.batch
        save(r, r["name"])
        new.append(r)
    del base
    free()

ad = HFBackend(adapter=str(adapter))
for c, m in runs:
    banner(f"adapted ({a.name}) · {c} · {m}")
    r = evaluate.run(ad, pick(c), c, mode=m, k=a.k, temperature=a.temperature, batch_size=a.batch, label=a.label)
    r["name"] = f"adapted-{c}-{m}"
    r["adapter"] = a.adapter
    r["adapter_origin"] = "instructor" if a.label == "recorded" else "student"
    r["evaluation"] = "live"
    r["batch"] = a.batch
    save(r, r["name"])
    new.append(r)
del ad
free()

shutil.copyfile(adapter / "train_meta.json", out_dir / "train_meta.json")   # byte copy: params / rows / time cited from here

# ---- verdict: trained contract → base best prompt vs adapted zero; untrained → regression base few vs adapted few --
bases = {**refs, **{r["name"]: r for r in new if r["name"].startswith("base-")}}
mine = {r["name"]: r for r in new if r["name"].startswith("adapted-")}
main_ad = {n: json.loads((R / f"{n}.json").read_text(encoding="utf-8"))
           for n in (f"adapted-{c}-{m}" for c, m in runs) if (R / f"{n}.json").exists()}
per = {}
for c in contracts:
    for n, r in mine.items():
        if r["contract"] == c:
            assert any(b["task_ids"] == r["task_ids"] for b in bases.values() if b["contract"] == c) or a.allow_no_ref, \
                f"{n}: không cùng task IDs với base"
    if c in trained:
        # same rule as step 3: max pass^k over the base prompt modes, ties go to the earlier mode (zero < few < many)
        cand = sorted((b for b in bases.values() if b["contract"] == c), key=lambda b: MODES.index(b["mode"]))
        best = max(cand, key=lambda b: b["pass_k"]) if cand else None
        adz = mine.get(f"adapted-{c}-zero")
        per[c] = {"trained": True, "best_base_prompt": best and best["mode"],
                  "pass_k": {"base_best": best and best["pass_k"], "adapted": adz and adz["pass_k"]},
                  "tokens_per_solved": {"base_best": best and best["tokens_per_solved"],
                                        "adapted": adz and adz["tokens_per_solved"]}}
    else:
        b, r = bases.get(f"base-{c}-few"), mine.get(f"adapted-{c}-few")
        per[c] = {"trained": False, "regression": {"base": b and b["pass_k"], "adapted": r and r["pass_k"],
                                                   "delta": round(r["pass_k"] - b["pass_k"], 4) if b and r else None}}
main_meta = ROOT / a.main_adapter / "train_meta.json"
verdict = {
    "name": a.name, "adapter": a.adapter, "trained_contracts": trained, "k": a.k, "temperature": a.temperature,
    "batch": a.batch, "limit": a.limit,
    "config": {k: meta["config"][k] for k in ("r", "alpha", "target_modules", "lr", "epochs", "effective_batch")},
    "rows": meta["dataset"]["rows"], "train_wall_s": meta["wall_s"],
    "trainable_params": {"bonus": meta["trainable_params"],
                         "main": json.loads(main_meta.read_text(encoding="utf-8"))["trainable_params"]
                         if main_meta.exists() else None},
    "per_contract": per,
    "main_adapter_same_runs": {n: {"pass_k": r["pass_k"], "pass1": r["pass1"]} for n, r in main_ad.items()},
}
(out_dir / "compare.json").write_text(json.dumps(verdict, indent=1, ensure_ascii=False), encoding="utf-8")
rows = ([dict(r, name=f"step3 · {n}") for n, r in sorted(refs.items())]
        + [dict(r, name=f"step3 · {n} (adapter chính)") for n, r in sorted(main_ad.items())]
        + [dict(r, name=f"{a.name} · {r['name']}") for r in new])
md = (f"# Bonus · {a.name} · {a.adapter}\n\n" + evaluate.table(rows) + "\n\n```json\n"
      + json.dumps(verdict, indent=1, ensure_ascii=False) + "\n```\n")
(out_dir / "summary.md").write_text(md, encoding="utf-8")
print("\n" + evaluate.table(rows))
print(json.dumps(verdict, indent=1, ensure_ascii=False))
print(f"→ {out_dir}")
