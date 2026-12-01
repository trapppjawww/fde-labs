# C2 — Datasets that matter

**Tag:** `c2-v1`  
**Last verified:** 2026-12-01 (GitHub Actions, recorded, Python 3.10 and 3.12; $0; no model calls)  
**Prerequisites:** C1.

A taxonomy is only useful if the set you grade on actually contains the failures you care
about. This lab starts from a 420-trace **pool** of the same planted-bug support agent as
C1 (400 organic `prod_sample` traces, including 250 failures, plus 20 synthetic traces
labeled with a `synthetic_dimension`). Your job is to publish a **golden set** of at least
200 cases, with provenance, a uniform corpus version, and a dev/test split.

You will:

1. Sample from `data/traces_pool.jsonl` (and the matching expert labels) rather than
   inventing new conversations.
2. Aim for **at least 50 organic failures** in 200+ cases, covering **at least four**
   failure types, and keep **at least 40** correct (`ok`) cases so the set is not only
   failures.
3. Label every synthetic row with its dimension. Do not pretend a template is organic.
4. Split into `dev` and `test` with **no shared ids**, and at least **20 failures in test**.
5. Give every row a provenance note and a single corpus `version`.

The reference set in `solution/` is one sampling that meets the rubric (200 cases, 108
organic failures, all seven failure types, 12 synthetic, 121/79 dev/test). You may build a
different 200 as long as the rubric passes. `python data/make_golden.py` rebuilds the
reference set.

## Run it

```bash
# inspect the pool
python3 -c "from corpus import read_jsonl; from collections import Counter
from pathlib import Path
t=read_jsonl(Path('data/traces_pool.jsonl'))
print(len(t), Counter(x['source'] for x in t))"

# edit starter/dataset.json and starter/cases.jsonl  (one JSON object per case)
python check.py                     # grades YOUR dataset
LAB_TARGET=solution python check.py
python check.py --ci                # setup + tests + the reference set, $0
```

No model is called. Copying ids from the pool is the work; writing new answers is not.

## The rubric

| Rule | Threshold |
|---|---|
| Size | ≥ 200 cases, unique ids, all of them in the pool |
| Organic failures | ≥ 50 with `source=prod_sample` and a non-`ok` primary |
| Coverage | ≥ 4 failure types and ≥ 40 `ok` cases |
| Split | every row is `dev` or `test`; no id in both; ≥ 20 test failures |
| Provenance | every row has a provenance note and one shared `version` |
| Synthetic | every `source=synthetic` row has `synthetic_dimension` |
| Labels | if you write a `primary`, it must match the pool's expert label |

`dataset.json` also needs a `name`, a `version`, and a short `description`.

A case row looks like:

```json
{
  "id": "t041",
  "split": "dev",
  "source": "prod_sample",
  "version": "corpus-v1",
  "collected_at": "2026-11-02",
  "provenance": "organic prod_sample from traces_pool.jsonl (planted-bug corpus corpus-v1)",
  "primary": "hallucinated_fact"
}
```

## What's in this folder

| Path | Role |
|---|---|
| `data/traces_pool.jsonl`, `data/expert_labels_pool.jsonl` | the 420-trace pool |
| `data/expert_taxonomy.json` | the C1 expert scheme (for the `primary` field) |
| `data/make_corpus.py`, `data/make_golden.py` | regenerate the pool or the reference set |
| `starter/dataset.json`, `starter/cases.jsonl` | your work (starts too small on purpose) |
| `solution/` | a set that passes the rubric |
| `dataset.py`, `check.py` | the rubric and the harness |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

## Sources

- Golden sets for agent evals are usually a few hundred carefully chosen traces, not a
  random million-row dump: you want enough failures to estimate recall, and enough
  successes so a checker that always flags "fail" cannot hide.
- Synthetic data is useful for rare dimensions (a policy edge, a PII pattern) when it is
  labeled as synthetic and those dimensions are named. Mixing it into "organic" production
  counts fools you later, when the template no longer matches live traffic.
- A held-out `test` split is where you report; `dev` is where you adjust an evaluator (C3).
  Items must not appear in both.
