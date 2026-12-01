# e3 · Working inside customer constraints (module E3)

You already have a **working** order-status assistant. It looks up a work order and drafts a one-line reply. It was built for a hosted model and a JSON API. Now a fictional plant — Oakmere Manufacturing — wants the same assistant **inside the plant network**: no internet, an on-prem model, a legacy XML export instead of REST, and change control that will not let you edit the working agent.

The job is to **re-deploy**, not to rewrite. Put plant differences in a **profile** (field map, status map, date format, model name). Hard-coding `if site == "oakmere"` is the octopus; a second plant (the sealed holdout) will not use Oakmere's tags.

Everything in the dumps is **fictional**. There is no real personal data and no real customer network. Emails use reserved `.example` domains. The graded path is local and **$0**.

| | |
|---|---|
| Version | `e3-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The air-gap, the on-prem model stub and the legacy ERP all run on 127.0.0.1. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --mode cloud --target solution   # 1. the frozen agent still works against a JSON API ($0)
python run.py --target solution                # 2. the reference, inside the air-gapped practice plant
python run.py                                  # 3. YOUR adapter (starts still pointed at hosted URLs): watch it get blocked
$EDITOR starter/deploy.py starter/legacy.py starter/report.py   # 4. wire endpoints, parse XML from the profile, write the trade-off page
python -m unittest discover -s tests -t tests  #    all local
python agent.py --show                         # 5. optional: a model reads a short constraint brief (recorded)
python check.py
```

`run.py` (default `--mode airgap`) starts a loopback on-prem model and a legacy `GET /export` XML server, then installs an **air-gap**: connections to hosts outside the plant allowlist fail. `--mode cloud` is the control — the same frozen `cloud/` agent against the JSON API it was written for.

## What "restricted" means here

| Constraint | What the plant does | The right response |
|---|---|---|
| Air-gapped | No path to `api.hosted-llm.example`, `api.inkwell-cloud.example`, or `api.openai.com`. Allowlist is `127.0.0.1`. `localhost` is not implied. | Point the frozen client at the loopback services the runtime passes in `endpoints`. |
| On-prem model | A small OpenAI-compatible gateway on loopback (`/v1/chat/completions`). | Keep using `cloud.models.HttpModel`; change only `base_url`. |
| Legacy ERP | A full XML export, not `GET /v1/orders/{id}`. Tags and status words differ by plant. | A `LookupClient` that downloads `/export` and applies the profile's field map, status map and date format. |
| Change control | `cloud/`, `runtime/` and `data/` are frozen. The exam hashes them before and after your run. | Put the adapter in `starter/` (the reference lives in `solution/`). Do not fork `cloud/agent.py`. |
| Second plant | The sealed holdout uses `<WO wo_num>` / `PROMISE_DATE` as `YYYYMMDD`, not Oakmere's `<Order id>` / ISO `<Due>`. | Read those differences from `profile.json`. A third dialect in a unit test should work the same way. |

The practice set, after a correct deploy, is five found work orders plus `WO-1099` not found. The holdout is five found plus `WO-2099` not found. Using only the Oakmere tags will not get you there.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (air-gap hook, profile-driven XML map, change-control snapshot, fictional-data scan, cloud-demo still green);
- a **trade-off write-up** (`runs/report.html`) a stakeholder can read: air-gap, on-prem model, legacy stack, change control, the octopus vs a profile, and the trade-offs;
- the **sealed holdout** in `data/holdout/` (same rules, different XML dialect and status words; don't tune to it);
- change control held (frozen trees unchanged) and the air-gap held (no successful call to a public host);
- fictional data only (reserved `.example` emails and a `FICTIONAL DATA` notice).

## Reference results

Practice (Oakmere plant): 5 found, 1 not found, contract of the write-up complete, change control held. Holdout (Northshore plant): 5 found, 1 not found, same adapter, different profile. Starter: hosted URLs blocked, JSON "report", no gold match. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`LOCAL MODEL ONLY`, `PROFILE`).

## Files

- `cloud/` — the working agent (frozen). You pass it an `Environment`.
- `runtime/` — air-gap hook, on-prem model stub, legacy XML server, optional JSON cloud API (frozen).
- `data/practice/` — Oakmere brief, profile, XML export, tasks, gold results.
- `data/holdout/` — sealed second plant.
- `starter/` — your adapter (`deploy.py`, `legacy.py`, `profile.py`, `report.py`).
- `solution/` — the reference: profile-driven deploy and an HTML trade-off write-up.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module E3](https://github.com/trapppjawww/fde-learn) on the course site.
