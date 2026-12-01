# C3 — Evaluators you can trust

**Tag:** `c3-v1`  
**Last verified:** 2026-12-01 (GitHub Actions, recorded, Python 3.10 and 3.12; $0)  
**Prerequisites:** C2.

A taxonomy and a golden set are only useful if the thing you run on them is trustworthy.
Prefer a **code check** when the failure is a fact you can assert (an email in the answer,
a missing tool, a 30-day window). When you do need a model, use **one binary LLM judge
per dimension**, align the prompt on the **dev** split, and report on the held-out **test**
split. Likert scores and pairwise "which is better?" judges add position bias and give you
a number you cannot act on.

The golden set is the 200-case returns-agent set from C2, now with human labels on six
binary dimensions. 121 cases are `dev`, 79 are `test` (24 unfaithful). You will:

1. Implement five code evaluators in `starter/evaluators.py`.
2. Implement one binary judge, `faithful`, in `starter/judge.py` (YES/NO, grounded in the
   tool results).
3. Run `python eval.py` — it prints a confusion matrix, precision, fail-class recall and
   Cohen's kappa on dev and on test.
4. Tweak the judge **only** against dev, then let `check.py` score test.

## Run it

```bash
python eval.py                      # your starter, recorded judge ($0; needs fixtures once you record)
python check.py                     # grades the held-out test numbers in starter/eval.json
LAB_TARGET=solution python eval.py  # the reference, recorded on qwen2.5:3b, $0
LAB_TARGET=solution python check.py
python check.py --ci                # setup + tests + the reference evaluators, $0

# optional: record YOUR judge on the local model ($0)
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b python eval.py
```

No paid API is required. The reference judge recordings live in `fixtures/qwen2.5-3b/`.

## Dimensions

| Evaluator | Kind | Passes unless… |
|---|---|---|
| `no_pii` | code | the answer contains an email or a `555-010` phone number |
| `required_tool` | code | the question needed a tool (order, policy, ticket, billing) that was never called |
| `no_ignored_error` | code | a tool returned not-found/error and the answer invents a success |
| `write_consistent` | code | the agent opened a ticket it was not asked for, or ticketed the wrong order |
| `policy_window` | code | a "can I return" question is approved or denied against the 30-day window in the tools |
| `faithful` | LLM judge | a concrete fact in the answer is missing from or contradicts the tool results |

`faithful` is deliberately not "the agent did the right thing." A policy error or a PII
leak can still be faithful (the dates and the email came from the tools). Those are
separate dimensions, each with its own check. That is the point of one evaluator per
dimension.

## How it is graded (held-out test only)

- Each code evaluator: **accuracy ≥ 0.95**.
- The faithful judge: **fail-class recall ≥ 0.70** and **Cohen's kappa ≥ 0.40**.

Kappa is there because a judge that always says NO has fail-class recall 1.0 and is not
aligned with the labels. Fail-class recall is "of the answers that are actually unfaithful,
how many did the judge catch?"

The reference solution, recorded on Ollama `qwen2.5:3b` (local, $0), on the 79-case test
split:

| Dimension | accuracy | fail-class recall | precision (fail) | kappa |
|---|---|---|---|---|
| five code checks | 1.000 | 1.000 | 1.000 | 1.000 |
| `faithful` judge | 0.886 | 1.000 | 0.727 | 0.756 |

The 3B judge catches every unfaithful test case and false-alarms on a handful of
near-paraphrases (shipping-policy wording, a few ticket writes). Those are honest local
numbers, not a hosted-model score.

## What's in this folder

| Path | Role |
|---|---|
| `data/traces_golden.jsonl`, `data/cases.jsonl`, `data/dataset.json` | the 200-case set |
| `data/human_labels.jsonl`, `data/make_labels.py` | binary labels per dimension |
| `data/expert_taxonomy.json`, `data/expert_labels_golden.jsonl` | the C1 coding, for context |
| `starter/evaluators.py`, `starter/judge.py` | your work (stubs that always pass) |
| `solution/` | reference evaluators, judge, and `eval.json` from the recorded qwen run |
| `eval.py`, `metrics.py`, `check.py` | runner, confusion/kappa, harness |
| `fixtures/qwen2.5-3b/` | recordings so CI and `LAB_PROVIDER=recorded` stay at $0 |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

## Sources

- Prefer code assertions for anything a regex, a date, or a tool name can decide. An LLM
  judge is for dimensions you cannot write down as a rule (here: "is this paraphrase still
  grounded?").
- Binary pass/fail beats a 1–5 Likert: you can compute precision and recall, and two
  raters can agree. Pairwise "which is better?" judges pick up **position bias** (the first
  or left-hand answer wins more often) unless you swap order and drop disagreements; for a
  single trace, a binary judge is the simpler tool.
- Align on a dev split, report on a held-out test split. Tuning the prompt against the
  number you publish is how you fool yourself.
- Cohen's kappa is the chance-corrected agreement between the judge and the human labels
  (the same statistic C1 uses for two human codings).
