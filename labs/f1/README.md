# f1 · Discovery role-play (module F1, ungraded)

Practice a discovery conversation with a **fictional** customer persona who is holding hidden facts. This folder is **not graded** and is **not run in CI**. There is no `check.py`. Score yourself with the rubric and checklist on the course site (module F1).

`FICTIONAL DATA. Invented for the field-craft labs. No real personal data.`

Hearth & Tally (invented) asked for "an AI chatbot for the archive." Your job is to find the real workflow and write a problem statement.

```bash
python roleplay.py --stub          # $0, no model, no key
python roleplay.py --reveal        # hidden facts, after you write your problem statement
# optional: your model or local Ollama through labkit
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python roleplay.py
```

Do not peek at `persona.json` if you want a fair practice. Official OpenRouter `:free` reference recordings are not shipped yet; labkit will refuse any `LAB_REFERENCE=1` model id that does not end in `:free`.
