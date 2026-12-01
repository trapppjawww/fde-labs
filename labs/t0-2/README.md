# t0-2 · Refactor a brittle prompt, and prove it (module 0.2)

`prompts/v0_brittle.txt` asks a model to triage support tickets. It "works" when you eyeball it,
and scores **0%** against a contract. Rewrite it in `starter/prompt_v1.txt` and prove the
improvement with a 30-case eval, then check it once on 10 held-out cases.

| | |
|---|---|
| Version | `t0-2-v3` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~90 min |
| Cost | $0 with Ollama. Recorded mode replays v0 and the reference only |

## Steps

```bash
cp .env.example .env
python eval.py prompts/v0_brittle.txt --failures          # recorded: see how v0 fails
$EDITOR starter/prompt_v1.txt                             # write your prompt
# score YOUR prompt (needs a model; $0 route = Ollama):
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py starter/prompt_v1.txt --failures
# iterate on dev only; when happy, run the holdout ONCE:
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py starter/prompt_v1.txt --set holdout
python check.py
```

Ollama setup is in module L.7 (just in time at A1); for this lab: install Ollama, `ollama pull qwen2.5:3b`.
Any provider works: set `LAB_PROVIDER`/`LAB_MODEL` (and the key in `.env`).

## Output contract

One line of JSON, nothing else: `{"category": "billing|technical|account|cancellation|other", "urgent": true|false}`.
Code fences, extra keys, capitalised categories or prose all fail the format check. That's deliberate.

## Files

`data/dev.jsonl` (30) · `data/holdout.jsonl` (10, don't tune on it) · `prompts/v0_brittle.txt` ·
`starter/prompt_v1.txt` (yours) · `solution/prompt_v1.txt` (reference; try first) · `eval.py` · `check.py`
