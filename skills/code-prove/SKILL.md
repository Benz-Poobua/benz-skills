---
name: code-prove
description: Choose and run the check that covers EVERY input, size or thread order - random properties with shrinking, all small cases, SMT solver, model checker, Miri, Lean proof. Use for index arithmetic, padding, splits, schedulers, locks, resume logic, unsafe Rust, integer overflow, or when asked to prove, verify formally, or find a race or deadlock.
---

# code-prove

A test shows one input. These methods cover all of them, for a model or a size that must be named. Numerical
gates (analytic answers, dot tests, tolerances) stay in `benz:code-verify`. Worked examples of every method, runnable:
`../../../sigGP/14_proof/notebooks/` (CS Book, Module 14); tools: `../../../sigGP/src/` (`proptest.py`, `smt.py`, `modelcheck.py`,
`leanrun.py`).

## 1. State the promise

One sentence that can be false: "every row is claimed once", "slot of lag m holds lag m only, for L >= N + M". Name what may
break it: inputs, sizes, order of events, or rules of the language. Completion: the sentence is written beside the code.

## 2. The question picks the tool

| what may break the promise | first tool | then |
|---|---|---|
| input values; fast kernel vs slow one | random property + shrinking (Hypothesis, proptest, or `proptest.py`) | all small cases |
| a size: odd, zero, one row left, window = lag | all sizes up to ~50, exhaustively | Lean `omega` |
| 32-bit wrap, bit tricks, a small float formula | SMT solver (z3, bit vectors or Float32): assert the NEGATION, want `unsat` | Lean `bv_decide` |
| order of threads, crashes, lost replies, slots | model checker (`modelcheck.py::explore`, breadth first, about 30 lines) | loom, TLA+ |
| `unsafe` Rust | `cargo +nightly miri test` on small tests | read the SAFETY comment against the code |
| a statement for every n (network, split, transpose) | Lean 4 core: `omega`, `simp`, `induction` | second checker |
| comparator network | all 2^n zero-one inputs | the zero-one principle is proved in `../../../sigGP/lean/ZeroOne.lean` |

A race is never cleared by repetition: the same wrong scheduler failed 0 or 1 times in 200 runs, and a model of 3 workers and 6 rows
showed it at once.

## 3. See it fail

Run the check on a wrong version (pad one sample short, load + store instead of compare-and-swap, a sign dropped). A check that
has never been red proves nothing. Completion: both outputs are kept, the refusal and the pass.

## 4. Join the model to the code

Write which lines the model stands for and what it leaves out. Then test the joint: the Lean or Python formula against the
real function on a few thousand inputs. The proof covers the model; only this test covers the program.

## 5. Report the scope in the same sentence

"No row claimed twice: 3 workers, 6 rows, atomic steps, 5495 states." Not "the scheduler is verified". For Lean, also read
`#print axioms`: `sorryAx` means unfinished (Lean ACCEPTS the file, with a warning), `..._native...` means the compiler is trusted.

## 6. When a check goes red later

Decide first: did the code break the promise (bug), or did the design change and the model not (drift)? Fix that one.
Weakening the model until it is green is the one forbidden repair.

## Traps measured in sigGP

- Example tests with quiet ends pass a correlation that wraps around; draw records without zeros.
- `all values up to 255` misses an overflow at 2^31 and a float sum that depends on its order.
- A theorem over `Nat` or `Int` says nothing about `u32` or `float32`; `Nat` subtraction stops at 0.
- A shrinker that steps by one does not come back from 2^31: halve the step.
- A deadlock test needs as many failures as slots; with one slot the model shows it in seven steps.
- An empty input can crash where n = 1 reads past the end silently: test both.
