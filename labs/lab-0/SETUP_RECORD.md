# My L-min setup record

Fill this in on your own copy. It holds **no secrets** — never paste a key here.
`python check.py` reads the checkboxes (`[x]`).

Recorded on: YYYY-MM-DD

## L.1 GitHub protections on my copy (tick what is ON)

Recommended: a **public** copy with no secrets in it. Secret scanning runs free; **turn repo push protection ON yourself** (it is off by default even on public repos); enable Actions if this is a fork; install gitleaks as the second layer.
Private copy on GitHub Free (alternative): none of the repo-level items below are offered; tick the account and local items, and treat gitleaks as your main guard.

- [ ] My copy is public (with no secrets in it)
- [ ] Secret scanning / Secret Protection enabled (Settings → Advanced Security) — public copies only
- [ ] Push protection enabled on the repo (I turned it on explicitly) — public copies only
- [ ] Branch protection or a ruleset on `main` (block force-push / deletion) — public copies, or GitHub Pro
- [ ] "Push protection for yourself" is on in my account settings (covers pushes to public repos)
- [ ] Actions enabled on my copy (forks start with Actions disabled)
- [ ] Local pre-commit secret scan installed (`pre-commit install` or `scripts/install-hook.sh`) — the layer that also covers private repos

## L.3 My route (tick exactly ONE)

- [ ] $0: recorded mode only
- [ ] $0: local model (Ollama / LM Studio)
- [ ] $0: free tier (OpenRouter `:free` model, rate-limited; or Gemini free tier, which may use my data)
- [ ] Paid key on one provider

If you ticked "Paid key", confirm all three:

- [ ] The key is in a project/workspace used only for this course
- [ ] The key has an expiry date (OpenAI, Anthropic, OpenRouter), or I set a rotation reminder (Gemini has no key expiry)
- [ ] Before first use: a spend limit is set AND prepaid credit is small with auto-reload OFF
