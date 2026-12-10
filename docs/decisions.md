# Decision log

The decisions behind this method, in the Agent Governance Starter Kit's format.
One entry per decision, newest last. Ids are never reused.

## D-001: Safety rules run before the score
- Date: 2026-12-10
- Decision: Work that is too risky (risk 75 or more), or hard to undo and felt directly by the customer, stays with a person whatever its AI fit score.
- Why: A blended score can be outvoted by volume. Some mistakes cost money, a contract or trust and can't be taken back; no amount of saved time makes up for them.
- Owner: repo-owner
- Reversible: yes

## D-002: Risk reads small trials cautiously
- Date: 2026-12-10
- Decision: Risk uses the upper end of the trial's error rate (one-sided 95% Wilson bound), capped at 15%, for 60% of the score; the harm of one mistake is the other 40%.
- Why: 0 errors in 30 cases is weak evidence. Using the cautious end stops a short, lucky trial from looking safe.
- Owner: repo-owner
- Reversible: yes

## D-003: AI works alone only on what customers don't see and is easy to undo
- Date: 2026-12-10
- Decision: A task that clears the automate bar still drops to "AI drafts, a person approves" if customer impact is 50 or more or the undo score is below 50.
- Why: Drafting keeps most of the time saving (a review takes about a third of the time) while a person stays accountable for what the customer receives.
- Owner: repo-owner
- Reversible: yes

## D-004: Judge the rules against outcomes they never saw
- Date: 2026-12-10
- Decision: Sorting sees only the trial; results are scored against each task's hidden true error rate, and checked across 30 other made-up teams.
- Why: Scoring a rule on the same evidence it used would make any rule look good. One team is an anecdote.
- Owner: repo-owner
- Reversible: yes

## D-005: Made-up data only
- Date: 2026-12-10
- Decision: All tasks, volumes, trials and numbers come from a committed generator with a fixed seed. No data file, real figure, company, customer or tool name is committed.
- Why: The point is the method. Real figures next to made-up ones would mislead, and could expose someone's data.
- Owner: repo-owner
- Reversible: no, by design
