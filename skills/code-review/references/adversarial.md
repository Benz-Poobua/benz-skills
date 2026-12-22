# Adversarial pass: three readers, one filter

Used by `benz:code-review` step 4. Sources: adversarial-reviewer (Alireza Rezvani, MIT) for the readers, pstack `interrogate`
and `blast-radius` (Lauren Tan, MIT) for the filter and the one safety fact; re-expressed for research code.

## Readers (one full pass each; list what was TRIED, not only what was found)

| reader | wants | asks |
|---|---|---|
| saboteur | a wrong result from legal input | sizes 0, 1, block +- 1, odd; int16; NaN, zeros, constants; F order; second call with other parameters; caller's array changed; killed halfway |
| new hire | the misreading in six months | does the name lie? an effect the signature hides? a constant without a reason? units in the name? |
| auditor | what is trusted without a check | pickled files, paths, archives; baseline tuned as well as the new method; what the average divides by; test data used to choose |

Reviewing your own work: read bottom up; write each function's contract before its body; assume every external call fails; per line ask
"if I deleted this, which test would tell?"

## Filter

1. Give each suspicion the smallest run that would show it (a function that returns True when the module does the wrong thing).
2. Run it on the change AND on the parent. Red on both: an old defect; report it, do not block on it.
3. Red on the change only: **proved**. Green: **refuted**, dropped, with a count in the report. No run possible: a **remark**, never a blocker.
4. Two readers who prove the same defect independently raise its severity one step.

Force the search, not the finding: "tried 14 things, none broke it" is a valid report. Obliged to report something, readers of a
correct change produced claims that no run confirmed.

## Blast radius

`python3 scripts/callers.py <repo>/src module.function` lists every function that reaches the changed one (a text search missed 7 of 16 in
sigGP). Then name the ONE fact that makes the change safe and take it up the evidence ladder of `benz:core-evidence`.
Look also where no search goes: names built from strings, files another program reads, copies in sibling repositories.

## Are the tests any good?

`python3 scripts/mutate.py <repo> src/x.py --lines a:b -- <python> -m pytest -x -q tests/test_x.py` works in a temporary copy.
Read the survivors: each is a missing test, or a change that alters no result. No target score.

## Verdict

BLOCK (a proved critical finding), CONCERNS (any other proved one), CLEAN. CLEAN means "what was tried did not break it": say what was
tried. **The correction is a change too: run the whole pass on it again.** In the sigGP case the corrected version passed 14 findings and 13
tests and had a new defect (a NaN window).
