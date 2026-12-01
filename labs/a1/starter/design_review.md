# A1 design review

For each scenario: pick the **simplest** pattern that meets the requirement and defend it with numbers
(from your eval table, or estimates with your working). `python check.py` checks the format; the rubric in
the README (and on the site) is how a reviewer grades the content.

Patterns: code, augmented, chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, agent

## S1 Moderation

A social app must flag hateful posts before they're shown. About 50,000 posts a day. Missing a hateful post is far worse than a false alarm, and each post must be decided within 2 seconds.

Pattern: TODO
Simpler option considered: TODO
Evidence: TODO
Why: TODO
Risk and guardrail: TODO

## S2 Support inbox

A SaaS company gets 3,000 tickets a day. Billing, technical and account questions each go to a different team and need a different reply style and different knowledge.

Pattern: TODO
Simpler option considered: TODO
Evidence: TODO
Why: TODO
Risk and guardrail: TODO

## S3 Contract review

A legal team wants each supplier contract turned into a fixed table of 9 clauses (term, liability cap, ...), then a one-page risk memo written from that table. Lawyers must be able to check the table on its own.

Pattern: TODO
Simpler option considered: TODO
Evidence: TODO
Why: TODO
Risk and guardrail: TODO

## S4 Brand copy

Marketing wants product descriptions that pass a written checklist: 40-60 words, no banned claims, the brand's tone. Today a human sends drafts back with notes two or three times.

Pattern: TODO
Simpler option considered: TODO
Evidence: TODO
Why: TODO
Risk and guardrail: TODO

## S5 Failing tests

An engineering team wants an assistant that takes a failing CI run and proposes a fix. The fix might need changes in one file or in several, and nobody knows which files in advance.

Pattern: TODO
Simpler option considered: TODO
Evidence: TODO
Why: TODO
Risk and guardrail: TODO
