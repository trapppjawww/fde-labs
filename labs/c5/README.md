# c5 · Eval-driven CI: gate a regressing PR, report it in business terms (C5 + L.11)

You already know how to write evaluators (C3). This lab is what you do with them every week: **put the eval in CI**, **block a change that drops quality**, and **tell a stakeholder what that drop means**. The numbers come from a 40-case returns-agent golden set. The checks are ordinary code (`no_pii`, `required_tool`, `policy`) — no live model is required to run the gate.

The workflow file you would run on GitHub lives in **`templates/eval-gate.yml`**, not in `.github/workflows` of this course repo. You copy it into a clone or fork that **you** own (L.11). The course repositories never get that file under `.github/`, and nothing in this lab starts Actions on them. The **graded path is local and $0**: `python run_ci.py` is the same command the template runs.

| | |
|---|---|
| Version | `c5-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3–4 h (C5) + ~45 min (L.11) |
| Cost | $0. The gate scores precomputed traces with code checks. The optional dashboard-reading agent replays recordings, or runs on Ollama ($0). |

## Steps

```bash
cp .env.example .env
python run_ci.py --target solution --config experiments/current.json    # 1. reference: 34/40, ships
python run_ci.py --target solution --config experiments/regress.json    #    16/40, blocked
python run_ci.py --target solution --config experiments/improve.json    #    38/40, ships
python run_ci.py                     # 2. YOUR gate (starts as "always ships")
$EDITOR starter/gate.py starter/config.py starter/dashboard.py
python -m unittest discover -s tests
python check.py                      # 3. tests + sealed PRs + dashboard review
python agent.py --target solution --show   # 4. optional: recorded BLOCKED / PASSED
```

L.11, in a repo you own (a copy of this lab, not `trapppjawww/fde-labs`):

```bash
python scripts/install_workflow.py          # copies templates/eval-gate.yml into YOUR .github/workflows/
# then open a PR that points experiments/current.json at regress.json (red)
# and a follow-up that points it at improve.json (green)
```

`install_workflow.py` **refuses** if it sees a `trapppjawww/fde-labs` or `trapppjawww/fde-learn` remote, so a local typo cannot plant a workflow in the course repos. If you have Docker, `act` can run the copied YAML; it is optional and is not how this lab is graded.

## What you have to get right

- **One-line experiment swap.** `experiments/*.json` names the model, the prompt id and which output set to score. Changing one field is a model or prompt swap. The starter ignores the swap and always scores the baseline outputs, so a regressing PR looks fine.
- **A regression gate.** Block when `n < min_samples` (here 30), or when the pass rate falls more than `max_drop` (5 percentage points) below the baseline in `data/baseline.json` (34/40 = 85%). A 3-point dip on 40 cases still ships; a collapse to 16/40 does not; eight cases, even if they all pass, do not.
- **Confidence intervals on the dashboard.** Report a 95% **Wilson** interval so a stakeholder can see that 16/40 (about 26–55%) is not a noisy 85%. The gate itself uses the point estimate and the sample-size floor; the interval is for the page they actually read.
- **A one-page dashboard** in business terms: pass rate vs baseline, n, 95% CI, how many more customers per 40 would get a wrong answer, the ship-or-block call, and that this run cost $0 (recorded / code checks).
- **The template defaults to recorded mode** and calls `python run_ci.py`. Autograding in your fork is for your own feedback only — it is not a credential and is not reported to us.

## Assessment

`python check.py` grades `starter/`:
- the tests in `tests/` (evaluators, Wilson interval, the gate, config loading, the local runner, the template location, the installer);
- a **sealed exam**: `experiments/regress.json` (16/40) must be blocked, `improve.json` (38/40) must ship, `holdout-bad.json` (14/40) must be blocked, `small.json` (first 8 cases) must be blocked as too small;
- the regress and improve dashboards must pass the stakeholder review in `review.py`.

## Reference results

- The reference passes all 51 tests and the sealed exam (`python check.py --ci`).
- The starter's unit tests pass only because the not-yet-built paths are skipped or inverted; `check.py` fails the sealed exam (the gate always ships, including the 16/40 regression and the n=8 run) and the dashboard review.
- Step 4, recorded on Ollama `qwen2.5:3b` (local, $0): **2/2** dashboard decisions (`BLOCKED` / `PASSED`). Local-model results only.

## Files

| File | What it is |
|---|---|
| `starter/gate.py`, `starter/config.py`, `starter/dashboard.py` | your work |
| `solution/` | the reference; read after you've tried |
| `data/cases.jsonl`, `data/outputs_*.json`, `data/baseline.json` | the 40-case set, four output snapshots, the main-branch baseline (34/40) |
| `experiments/` | current / improve / regress / holdout-bad / small configs |
| `templates/eval-gate.yml` | the Actions workflow you copy into YOUR repo (L.11) |
| `scripts/install_workflow.py` | copies the template; refuses the course remotes |
| `run_ci.py`, `evaluate.py`, `metrics.py`, `review.py` | local runner, code checks, Wilson interval, dashboard rubric |
| `check.py`, `agent.py` | harness and optional recorded agent |

## Sources

- GitHub Actions billing, checked 2026-12-01: standard hosted runners are **free and unlimited on public repositories**. Private repositories draw from the account's included compute (GitHub Free includes $12/month, about 2,000 Linux 2-core minutes at $0.006/min). This course's copies stay private and do **not** run the workflow. If your own copy is private, recorded mode keeps the *model* cost at $0; minutes are still minutes.
- Forks start with Actions disabled (see L.1). Enable them on your fork before you expect a GitHub run.
- Wilson score interval for a binomial proportion; the 5-point drop limit and n≥30 are the gate this lab agrees with stakeholders, not a universal law.
- `act` (nektos) can run a workflow file locally if you have Docker. It is optional. Docker is not required here, and this box does not use it.
