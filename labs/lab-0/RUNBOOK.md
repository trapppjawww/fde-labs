# Leak runbook (L.2)

Goal: from "a key leaked" to "the leaked key is useless" in **under five minutes**.
Practise it with the fake key from `python drill.py plant`, never with a real one.

1. **Stop.** Don't push, paste, screenshot or forward it again. If it was pushed,
   posted or sent to a model or tool, assume it is compromised.
2. **Revoke at the provider first.** This is the step that actually protects you.
   GitHub's own guidance: once a secret is revoked, rewriting history is often unnecessary.
   - OpenAI: platform dashboard → API keys → revoke
   - Anthropic: Console → API keys → disable/delete
   - OpenRouter: Settings → Keys → delete
   - Gemini: Google AI Studio → API keys → delete
3. **Replace.** New project-scoped key, with an expiry and a hard spend cap set
   *before* first use (L.3). Put it in `.env` only.
4. **Remove it from your work.** Not yet committed: `git restore --staged <file>`.
   Committed but not pushed: `git reset --soft HEAD~1`, fix, recommit.
   Pushed: revoke (step 2) is what matters; then fix forward.
5. **Check usage and billing** for spend you don't recognise.
6. **Write down where it leaked** — commit, screenshot, chat, log, prompt, or an
   agent's tool output — and what you changed so it can't happen the same way.

This course's site has **no key fields anywhere**. Any page asking you to paste a
key "for the course" is phishing.
