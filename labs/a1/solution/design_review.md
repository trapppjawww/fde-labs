# A1 design review: reference answers

Reference answers. A good answer can choose differently if its evidence supports it.

## S1 Moderation

A social app must flag hateful posts before they're shown. About 50,000 posts a day. Missing a hateful post is far worse than a false alarm, and each post must be decided within 2 seconds.

Pattern: parallelization
Simpler option considered: One augmented call with a small model, plus a keyword pre-filter in code.
Evidence: In the reference table (qwen2.5:3b), 3 votes used 1,682 tokens per case vs 567 for one call: $0.23 vs $0.08 per 1k cases on gpt-6-luna, so 50,000 posts a day is about $11.50 a day. Locally Ollama served the votes one after another (7.9 s vs 3.7 s median); on a hosted API the 3 calls overlap, so latency stays near one call.
Why: False negatives are the costly error, so voting (flag if any 1 of 3 votes says hateful) trades a few false alarms for fewer misses, and running the votes in parallel keeps the 2-second limit. A single call is cheaper but has no second opinion; an agent adds latency and nothing the task needs.
Risk and guardrail: Flag-if-any-vote raises false alarms: send flags to a human queue and track the false-alarm rate weekly. Cap max_tokens and use a hard step of exactly 3 calls per post.

## S2 Support inbox

A SaaS company gets 3,000 tickets a day. Billing, technical and account questions each go to a different team and need a different reply style and different knowledge.

Pattern: routing
Simpler option considered: One augmented call with every team's instructions in a single prompt.
Evidence: In the reference table, routing cost 2 calls but the same 568 tokens per case as the 1-call baseline (567), because the router replies with about 5 tokens and the routed prompts are shorter: $0.07 vs $0.08 per 1k cases. Our policy is short; with three teams' long instructions the saving per ticket grows.
Why: The categories are known in advance and need different handling, which is exactly what routing is for. Each route's prompt can be tuned and evaluated on its own without breaking the others. An agent would be slower and harder to test for a fixed three-way split.
Risk and guardrail: A wrong route sends a ticket to the wrong team: log the label, sample misroutes weekly, and send low-confidence or unknown labels to a general queue.

## S3 Contract review

A legal team wants each supplier contract turned into a fixed table of 9 clauses (term, liability cap, ...), then a one-page risk memo written from that table. Lawyers must be able to check the table on its own.

Pattern: chaining
Simpler option considered: One call that writes the memo straight from the contract.
Evidence: In the reference table the chain averaged 1.89 calls per case: the code gate stopped bad extractions before the second call was paid for. Its extraction step fed into plain code scored 77.8% vs 5.6% when the model also made the decision, so the structured middle step is where the value is.
Why: The task splits into fixed steps with a checkable middle product: the 9-clause table. Chaining lets the lawyers review the table on its own and lets code validate it (all 9 fields present, dates parse) before the memo is written. The steps are known in advance, so orchestrator-workers or an agent aren't needed.
Risk and guardrail: Extraction errors flow into the memo: the gate rejects incomplete tables, and the memo prompt may only use the table, never the raw contract.

## S4 Brand copy

Marketing wants product descriptions that pass a written checklist: 40-60 words, no banned claims, the brand's tone. Today a human sends drafts back with notes two or three times.

Pattern: evaluator-optimizer
Simpler option considered: One call with the checklist in the prompt, plus code checks for word count and banned words.
Evidence: In the reference table the evaluator-optimizer averaged 4.61 calls and 3,166 tokens per case ($0.43 per 1k on gpt-6-luna, 16 s median locally): the most expensive pattern. For a few hundred descriptions a week that's still well under $1, against 2-3 human review rounds today.
Why: There's a written checklist to evaluate against and revisions demonstrably fix the issues, which is the case evaluator-optimizer is built for. Word count and banned words should be checked in code first (cheaper and exact); the model evaluator handles tone. A single call with no feedback loop would repeat today's human back-and-forth.
Risk and guardrail: Loops can run long: cap at 2 revision rounds, then hand to a human. Track how often drafts fail after the cap.

## S5 Failing tests

An engineering team wants an assistant that takes a failing CI run and proposes a fix. The fix might need changes in one file or in several, and nobody knows which files in advance.

Pattern: agent
Simpler option considered: Orchestrator-workers with a fixed plan, or a one-shot call given the failing test and the file it names.
Evidence: In the reference table the agent averaged 4.89 calls and 2,064 tokens per case ($0.26 per 1k on gpt-6-luna) with a step budget of 8, and it varied per question. A real repo task reads files and logs, so expect tens of thousands of tokens per attempt: still cents to a dollar, small next to an engineer's time.
Why: The number and identity of files to change aren't known in advance, so the path must be chosen while working: read the log, open files, run tests, edit. That's when an agent earns its extra cost and unpredictability. Try a one-shot call first for single-file failures, then escalate to the agent.
Risk and guardrail: Agents can loop, spend and touch the wrong files: run in a sandbox, enforce a step and dollar budget (L.6), require tests to pass, and have a human review the PR.
