# Solution Quality (`solutionQuality`): what it judges and how we simulate it locally

Paid check, Step 2 (after VT, VS, VF and TPQ pass; it runs next to RH). It costs 12 tokens, and the current reviewer
takes 6 to 23 minutes (369 to 1370 s; 3 Dec: stoolap r5 369 s, r4 469 s, lalrpop 28/29 Nov 1336/1370 s, stoolap 1 Dec 1104 s).
A solution edit or a description edit re-stales it (PLAYBOOK B5, B8, H-EDIT); a test-only edit does not. 3 Dec: stoolap
paid it at least 7 more times after description edits on the unchanged solution b5427ea5, all PASS (see
`agents/solution-quality/AGENTS.md`, "Description-only change").
This file refines PLAYBOOK E-SolQ and M7. If the two ever disagree, the PLAYBOOK wins until the board adopts the change.

Paths: `<T>` = `/Users/shivam/olympus-work/tasks/<task>`, `<V>` = `<T>/v<N>`, `<TK>` =
`/Users/shivam/Paperclip/olympus/team/toolkit/solutionQuality`, `<RAW>` = `/Users/shivam/Paperclip/olympus/team/calibration/raw`,
`<MEM>` = the memory folder named at the top of the PLAYBOOK. Evidence is cited by file; `[mem x]` = `<MEM>/olympus-x.md`.

---

## 1. What the platform check judges

### 1.1 Two reviewer generations

| Era | Output shape | Pass rule | Evidence |
|---|---|---|---|
| Before about 17 to 20 Nov 2026 | `evaluation`: `code_quality` and `solution_comprehensiveness`, each scored 1-3 (Not Met / Partially Met / Fully Met), plus `issues[]` (criterion, detail, evidence, severity, title); sometimes `test_results` (repo suite before and after). Ran 2-7 min. | FAIL when either score is 1/3 (Not Met). 2/3 still PASSED with notes. | `<RAW>/kh74c0e5….solutionQuality.json` (quality 1/3, FAIL), `<RAW>/kh752jk4….solutionQuality.json` (comprehensiveness 1/3, FAIL), `<RAW>/kh7bwvka….solutionQuality.json` and `<RAW>/kh7er36v….solutionQuality.json` (2/3, PASS), `<RAW>/kh77e9a4….solutionQuality.json` (test_results) |
| Current, seen 20 Nov to 2 Dec | `authorReport`: `blocking[]` ("BLOCKING: N wrong outputs"), each with the fields Input / Expected output / Received / Why / Suggested change; `notBlocking[]` ("CODE QUALITY (not blocking)"), each with category, text, where and a Suggested change. Runs 6-23 min. | PASS if and only if `blocking` is empty; non-blocking items never fail it. | `/Users/shivam/olympus-work/tasks/stoolap-decimal/v11/solq-r1.json` (4 blocking), `solq-r2.json` (1), `solq-r3.json` (0, PASS), `<RAW>/kh7a5rcw….solutionQuality.json` (0 blocking, 3 notes, PASS), `<RAW>/kh725c0v….solutionQuality.json` (= r3) |

Non-blocking categories seen: Gate, Design, Scope, Practice, Conventions, Clutter (solq-r1/r2/r3, kh7a5rcw).

### 1.2 How the current reviewer finds things (observed in its own reports)
- It builds base and gold as **release builds** and runs the **same input on both**: "Both queries succeeded with these
  answers before the change" (solq-r1 B2). "The same data in the pre-change FLOAT column compares equal" (solq-r1 B1).
- It **benchmarks** non-feature paths with a file DB and `PRAGMA CHECKPOINT`, "30 times each", taking medians "in
  repeated sessions". It **proves the cause with a code experiment**: "Moving only the new `TypedTarget::Decimal` arm
  body into an `#[inline(never)]` helper brings the same queries back" (solq-r1 B4). Its machine is x86_64, and it read
  the asm to find a stack spill that a local ARM bench did not show (`/Users/shivam/olympus-work/tasks/stoolap-decimal/solq/finding-3.md`).
- It runs the repo's **CI gates** with its own toolchain (clippy 0.1.95) and subtracts the errors the base already has:
  "The 7 other clippy errors under this toolchain … are already on the base" (solq-r1 N2).
- It tries **equivalent spellings of the same question** and cites the standard: simple CASE vs searched CASE, IN vs
  an OR chain, BETWEEN vs `>= AND <=`, with ISO/IEC 9075-2 6.12, 8.4 and 8.3 (solq-r2 B1). It also tries column vs
  literal, plain digits vs exponent, and joins (solq-r1 B1, B2).
- It reads the **repo docs** for usage that must keep working: "schema-management.md shows `ALTER TABLE users MODIFY
  COLUMN age FLOAT;`" (solq-r1 B3). It also checks docs the patch changed against behaviour (llms.txt, solq-r1 N5).
- It holds the patch to **its own conventions**: "The patch itself keeps other per-cell DECIMAL work out of line for
  this reason" (solq-r1 B4).
- It reports one or more classes per round, each time new ones (1 to 4 blockers per round). It can find a bug that the
  previous round's fix introduced (r2 B1 came from the r1-round fix) [mem solq-sim-before-paid] [mem stoolap-decimal].

### Compatibility checks from the 28 November LALRPOP result

Before reporting GO on a compiler or CLI refactor, run the same minimal inputs on the pinned and candidate binaries. Include documented flags and annotations, their defaults, and stdout and stderr diagnostics as well as exit status and generated output. The LALRPOP lane-table backend dropped its existing `#[LALR]` notice even though the reference passed every scored test. Replay the notice with the backend default and disabled. For work-count requirements, compare counts of the same actual operation under both modes. A closure-cache miss and an LR(1) expansion with attached lookahead are different operations.

Source: [Olympus process](https://shipd.ai/quests/olympus/docs/process) and `reviews/lalrpop-shared-v2/evidence/v18/hosted-quality-final.json`.

### 29 Nov to 3 Dec calibration (stoolap accepted, lalrpop v23)

- Non-default configuration perf: lalrpop v23 PASSED with "With LALRPOP_LANE_TABLE=disabled, a single-entry grammar
  takes about 10% longer to generate than before" as a non-blocking Practice note that adds "The default lane-table
  path is not slower." (the report gives no reason for not blocking).
  So R5 and rule 5 judge the default configuration; a slowdown seen only under a non-default env var or legacy
  backend is a note (`/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/lalr-view.json`, dynamicChecks.solutionQuality).
- SolQ PASS says nothing about rollouts. The same v23 then went Orion 0/7 FAIL_REGRESSION: solvers changed base
  helpers (`needs_rebuild`, `build_lalr_states`, `FirstSets::first1`) that in-crate unit tests in P2P call, and the
  grader logs "Resetting 3 existing test file(s) the agent edited ... to base", so the lib test target failed to
  compile (0/348). The hint was visible in SolQ: the 28 Nov Clutter note on test-only helpers kept with
  `#[allow(dead_code)]`, and v23 gold adds `needs_rebuild_for_options` next to `needs_rebuild`. Report such helpers as
  a rollout risk in the residual-risk section; they are not a SolQ item
  (`/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/runs-nov29/*/test-log.txt`, lines 1-20).
- The accepted stoolap draft's last SolQ (1 Dec, 1104 s) was PASS with 3 notes (Design: precision packed into
  `vector_dimensions`; Clutter: literal origin read from the token position; Practice: JSON COPY parses each object 3
  times). None of them was acted on (`stoolap-decimal/v15/view-final-0903.json`, a dump taken before Trial QA), and Trial QA
  and submit passed on 3 Dec (`/Users/shivam/olympus-work/OLYMPUS_CODEX_MEMORY.md`, stoolap 3 Dec 13:12 note).

### 1.3 Rubric

Ids R* are behaviour items (blocking today), Q* are code-quality items, M* are facts about how the check behaves.

| Id | Item | When it blocks | Evidence |
|---|---|---|---|
| R1 | Stated behaviour gold gets wrong on a realistic input, including inputs the hidden tests do not use | Any concrete input that contradicts a description sentence | solq-r1.json B1; `<RAW>/kh752jk4….solutionQuality.json`; [mem figment-interp-v3] (eager `$ref`, false cycle); [mem figment-strict]; [mem hbs-usage] |
| R2 | Regression against base: input that worked on base now errors (a refusal) or answers differently, and the description does not require the change. It is strongest when the description says existing usage keeps working, or when the repo docs show the usage | Always, when base gives a sensible answer | solq-r1.json B2 (39-digit literal now errors), B3 (MODIFY COLUMN refused; cites the docs); `<RAW>/kh7er36v….solutionQuality.json` (old era: weakened enum-table validation, then only 2/3) |
| R3 | Inconsistency: equivalent forms disagree on gold (IN vs OR chain, BETWEEN vs AND, simple vs searched CASE, CASE order, column vs literal, plain vs exponent spelling, join vs filter), or transitivity breaks | Always, unless a prior paid round rated the same item non-blocking (see 4.1 rule 3) | solq-r2.json B1; solq-r1.json B1 ("also breaks transitivity"), B2 ("depends on how the number is spelled") |
| R4 | Lost access path or plan on the same input vs base: index use, pushdown, storage-filtered aggregate, zone-map pruning, PK point reads; or O(n) becomes O(n^2) | A named path lost on the feature's main use case, or more than 3x. Sim: `solq_diff.py --plan-words` marks it PLAN_LOST | `/Users/shivam/olympus-work/tasks/stoolap-decimal/solq/finding-1.md` (EXPLAIN shows SeqScan, 22x); [mem solq-sim-before-paid]; `…/solq/fix-briefs/23-VERDICT-persistence-ddl.json` (our sim; zone maps, storage_filtered); `…/v11/solqsim/JUDGE.md` M2 (correlated subquery 90x) |
| R5 | Slowdown on non-feature hot paths (old types), release build, x86_64 | +8% blocked (cold FLOAT/INTEGER filters); +27-37% (SUM INTEGER) and +17-23% (SUM FLOAT, x86 stack spill) blocked. Sim: static MUST_FIX `R5-hot-inline` when new-type code sits inline in a base `#[inline(always)]` fn under a hot/fast-path comment (r1 B4 shape); the `#[cold] #[inline(never)]` helper version passed r2/r3 | solq-r1.json B4; `…/stoolap-decimal/solq/finding-2.md`; `…/solq/finding-3.md`; `…/v11/solution-v11.patch` vs `solution-v11c.patch` (`pred_passes`) |
| R6 | An existing repo test weakened, edited, deleted or deselected so that gold passes | Always. Sim: static MUST_FIX on ANY changed or removed line of an existing repo test file unless it is a pure API adaptation (same line once `.unwrap()`/`?`/`.expect(..)` are stripped). The v10 weakening changed only the condition line under `assert!(` | `…/solq/finding-1.md` ("which the repository's own test asserted (tests/plan_cache/explain_test.rs:83-90, 194-210, weakened by the patch)"); `…/stoolap-decimal/bundle/solution-v1.patch` (`plan.contains("amount > 50")` became `plan.contains("Filter")`); [mem solq-sim-before-paid]; PLAYBOOK H-GOLD |
| R7 | A universal or quantitative promise in the description that gold does not meet on realistic inputs beyond the test fixtures | Always | [mem grmtools-multistart] ("the universal '1.5x' promise is unachievable for grammars with many small start rules"); [mem lalrpop-shared] (v35: flat 30% bound, gold 1.39-1.46 on small grammars) |
| R8 | Comprehensiveness: a described entry point, wrapper type, feature configuration or edge is missing or only partly handled | Always (old era: score 1/3) | `<RAW>/kh752jk4….solutionQuality.json`; [mem figment-strict] (Either inner keys, `HashMap<String, IgnoredAny>`, deny_unknown_fields); [mem lalrpop-shared] (report lacks per-state users) |
| R9 | Panic or crash on a realistic input | Always | [mem figment-interp-v3] (byte slicing panicked on `${café}`) |
| R10 | Repo test suite: a test that passes on base fails on gold | Always | `<RAW>/kh77e9a4….solutionQuality.json` (`baseline_before_solution` / `baseline_after_solution`: 5329 passed both times) |
| Q1 | `cargo fmt --check` (the repo's CI gate) fails with the patch and passes on base | Today: non-blocking "Gate". Old era: quality 1/3, FAIL. **Sim: MUST FIX** | solq-r1.json N1; [mem glob-common-match] ("Solution Quality #1 failed Code Quality 1/3 (rustfmt >100 cols") |
| Q2 | `cargo clippy … -D warnings` (CI args) shows a new lint vs base with the reviewer's toolchain (clippy 0.1.95) or stable. Also `let _ = <owned value>;` (`.take()`, `.pop()`, `.remove(..)`, `mem::take`, ...) even when clippy is clean: the old reviewer called it a `let_underscore_drop` CI failure (that lint is allow-by-default in rustc, so a local clippy run may well pass; the static rule does not depend on it) | Today: non-blocking "Gate". Old era: FAIL. **Sim: MUST FIX** (static `Q2-let-underscore-drop`; write `drop(...)`). `let _ = <Result>` passed (kh725c0v, kh7a5rcw) and stays REVIEW | solq-r1.json N2 (collapsible_match); `<RAW>/kh74c0e5….solutionQuality.json` (`let _ = self.items[pos].take();`) |
| Q3 | Configured crate gates and constraints: `#![deny(missing_docs)]`, `missing_debug_implementations`, `unsafe_op_in_unsafe_fn`, MSRV, no_std, feature gating | Old era: lowers the quality score. **Sim: MUST FIX** if a gate fails | `<RAW>/kh70gw72…`, `kh73r58c…` (MSRV 1.57), `kh71tkea…` (no_std, fmt gate), `kh76ht1b…` (unsafe_op_in_unsafe_fn, missing_docs), `kh7d4nw2…` (`-D warnings`, rustfmt.toml) `.solutionQuality.json` |
| Q4 | Design: one rule implemented separately in each path instead of once where it belongs | Non-blocking; repeated in r1, r2 and r3 without blocking | solq-r1 N3 = solq-r2 N1 = solq-r3 N1 |
| Q5 | Scope: unsafe code or a micro-optimisation in a shared primitive that the feature does not need | Non-blocking | solq-r1.json N4 (`CompactArc::get_mut_slice`) |
| Q6 | Docs or comments that misdescribe behaviour, including docs that overclaim | Non-blocking (old era: 2/3) | solq-r1.json N5 (llms.txt casts); `<RAW>/kh7bwvka….solutionQuality.json` (size_hint "exact") |
| Q7 | Needless work on data the change does not target (a measured cost on a feature-adjacent path) | Non-blocking | solq-r2.json N2 (MODIFY rescales every DECIMAL column, 17% of the statement) |
| Q8 | Changed output for configurations that do not need the feature (generated code shape, headers, formats) | Non-blocking when behaviour is the same; R2 if observable | `<RAW>/kh7a5rcw….solutionQuality.json` N1 (single-start parsers now get `__start`) |
| Q9 | A new name that collides with an existing function of different meaning | Non-blocking | solq-r2.json N3 (`decimal_spec_of`) |
| Q10 | Clutter: an unexplained magic threshold, or a literal duplicated where the copies must stay in sync | Non-blocking | `<RAW>/kh7a5rcw….solutionQuality.json` N2, N3 |
| Q11 | Hygiene: no debug output, no grader- or test-talk in comments, no unrelated churn, no generated or config files without reason, no forbidden words | Old-era reasoning checks it; treat as MUST FIX | `<RAW>/kh70gw72….solutionQuality.json` ("no generated-file churn, debug code, grader-specific text, or unrelated edit"); `<RAW>/kh73r58c…` (same); `/Users/shivam/olympus-work/tasks/stoolap-decimal/v11/tq-r1.json` (TQ called a grading comment Clutter); PLAYBOOK D (forbidden words) |
| Q12 | Unit tests inside the solution's `src/` | SolQ accepts focused ones; VS fails if test.sh reports them outside F2P/P2P | `<RAW>/kh76ht1b….solutionQuality.json` ("raw-table tests are directly tied to the newly introduced invariants"); [mem hbs-usage] (VS FAIL on 7 `usage::test` unit tests) |
| Q13 | Repo layout invariants kept: size-pinning tests, cache-line budgets; no non-Copy or boxed state added to hot structs; no struct passed by value into a cold call | Breaks a repo test (R10) or causes a spill (R5) | [mem solq-sim-before-paid] (compiled.rs pins CompiledAggregate to 64 B; `Option<Box>` made SUM_FLOAT spill) |
| Q14 | Lint suppressions are narrow and justified | Accepted when narrow | `<RAW>/kh71tkea….solutionQuality.json` ("The only lint suppression is the narrow `clippy::too_many_arguments`") |
| M1 | The reviewer produces false positives; contests were removed on 17 Nov | Remedies: a real fix, a code comment explaining the invariant, or accepting the fail. Never loop paid re-runs. Foreseeable shape: a silent catch-all (`_ => None`) that swallows a variant of a small enum; static lists the swallowed variants (`M1-catch-all`, inventory C*) | `<RAW>/kh752jk4…` + [mem lalrpop-recovery] (Accept-span claim false, failed twice; the patch's `_ => None` swallowed `SimulatedReduce::Accept`); [mem ropey-longest-line]; [mem figment-strict] (alias claim false); [mem lalrpop-shared] ((b) false); [mem new-rules-2026-11-17] |
| M2 | Each round can surface new classes; fixing only the reported case loops ("close the full class") | The sim must close each class | [mem solq-sim-before-paid]; `/Users/shivam/olympus-work/discord-digest-2026-11-25/DIGEST.md` (SolQ section) |
| M3 | A fix can introduce the next blocker | Re-run the GENERATED metamorphic set (`solq_metagen.py`, every order of mixed-type operand lists) on every fixed area, not only the judge repros: our r2-round sim had the class (JUDGE M7) but tried `IN (d, e)` with two DECIMALs; r2 blocked on `IN (i, a)` (INTEGER first, then DECIMAL) | solq-r2.json B1 (the left-literal fix overwrote the shared operand); `…/v11/solqsim/JUDGE.md` M7; [mem stoolap-decimal] |
| M4 | Non-blocking items repeat across rounds | Predict them; they do not block | solq-r1 N3, r2 N1, r3 N1 |

---

## 2. Every real SolQ failure we hit (exact reasons)

| Task / draft | Round, date | Verdict | Reason (short quote) | Rubric | Evidence |
|---|---|---|---|---|---|
| stoolap DECIMAL kh725c0v v11 | r1, 25-26 Nov | FAIL, 4 blocking | (1) 2^63 FLOAT vs DECIMAL: "a = f is false and a < f is true" | R1, R3 | v11/solq-r1.json |
| | | | (2) "type error: DECIMAL scale 39 of the literal … exceeds 38", where base answered | R2, R3 | v11/solq-r1.json |
| | | | (3) "changing INTEGER to DECIMAL(10,2) is not supported", while docs show MODIFY COLUMN usage | R2 | v11/solq-r1.json |
| | | | (4) "About 8% slower on every run" on cold INTEGER/FLOAT filters (the DECIMAL arm was inlined into `pred_passes`) | R5 | v11/solq-r1.json |
| | | | Non-blocking: fmt; clippy collapsible_match; INSERT…SELECT exactness design; unsafe `get_mut_slice`; llms.txt casts | Q1, Q2, Q4, Q5, Q6 | v11/solq-r1.json |
| stoolap kh725c0v v11b | r2, 26 Nov | FAIL, 1 blocking | "`1.00000000000000001 IN (i)` is true and `= i OR = a` is true, but `IN (i, a)` … is false"; cause: `Op::DecimalLiteral` overwrites the shared operand | R3, M3 | v11/solq-r2.json |
| | | | Non-blocking: the design note again; MODIFY rescales every DECIMAL column; `decimal_spec_of` name collision | Q4, Q7, Q9 | v11/solq-r2.json |
| stoolap kh725c0v v11c | r3, 26 Nov | PASS | 0 blocking, 1 non-blocking (the same design note) | M4 | v11/solq-r3.json, `<RAW>/kh725c0v….solutionQuality.json` |
| stoolap kh725c0v v12 | r4, 27 Nov (469 s) | FAIL, 1 blocking | file DB, `PRAGMA CHECKPOINT`, then `ADD COLUMN s TEXT DEFAULT 'abc'`, then `MODIFY COLUMN s DECIMAL(5,2)` succeeded and sealed rows read NULL, where unsealed rows were refused; `retype.rs:84` converted the stored default with lenient `to_decimal` (no local sim ran on v12). r5 on b5427ea5 PASS, then every later round PASS | R1, R2 (L4 value source) | `stoolap-decimal/v12/checks-solq-r4.json`, `v13/checks-v13-solq.json` |
| lalrpop kh7a5rcw (candidate v18) | 28 Nov (1336 s) | FAIL, 1 blocking | the `#[LALR]` deprecation warning was gone for a single-entry grammar with the default backend ("never asks to drop the message"); 29 Nov v23 PASS with 3 notes | R2 | `reviews/lalrpop-shared-v2/evidence/v18/hosted-quality-final.json`, `tasks/lalrpop-shared/v21/lalr-view.json` |
| stoolap v10 | rounds 1-3, 21 Nov | FAIL x3 | (1) "every WHERE on an indexed DECIMAL column … is a full scan", 22x, and the explain test weakened; (2) SUM(INTEGER) "27-37% slower"; (3) SUM(FLOAT) "17-23% slower" from an x86 stack spill (non-Copy accumulator). Round 4 PASS | R4, R6, R5, Q13 | stoolap-decimal/solq/finding-1.md, finding-2.md, finding-3.md; [mem stoolap-decimal] |
| itertools sorted_incremental kh74c0e5 | 27 Sep | FAIL (quality 1/3) | "`let _ =` on `Option<T>` temporaries … triggers … `let_underscore_drop` … The repository runs Clippy with all warnings denied" | Q2 | `<RAW>/kh74c0e5….solutionQuality.json` |
| lalrpop recovery kh752jk4 | 27 Oct, twice | FAIL (comprehensiveness 1/3) | "Start-symbol action failures lose their rule span". FALSE POSITIVE: Accept productions are synthesized and infallible; contested | R8, M1 | `<RAW>/kh752jk4….solutionQuality.json`; [mem lalrpop-recovery] |
| glob (sureshb kh71dz50, earlier task) | 16 Oct | FAIL (quality 1/3) | "rustfmt >100 cols; repo CI runs cargo fmt --check" | Q1 | [mem glob-common-match] |
| Figment interp v3 | 23-30 Oct | FAIL x3+ | panic on a Unicode key path `${café}` (byte slicing); eager transitive `$ref`; a false cycle from a shared `tables` vec; site `$ref` defaults false cycle | R9, R1 | [mem figment-interp-v3] |
| Figment strict | 19-23 Oct | FAIL x4 | Either inner unread keys ignored; `HashMap<String, IgnoredAny>` reported entries; deny_unknown_fields reported only the first; `MapDe::drop` iterated leftovers when strict was off (real); an alias claim (false); untagged enum (contested as a serde limit) | R8, Q11, M1 | [mem figment-strict] |
| grmtools multi-start kh752jp1 | 2 Nov | FAIL (comprehensiveness 1/3) | "the universal '1.5x' promise is unachievable for grammars with many small start rules" (valid) | R7 | [mem grmtools-multistart] |
| lalrpop shared parser | late Oct (v8) and 19 Nov (v35) | FAIL x2 | (a) the report "doesn't show which public nonterminals use each state" (real); (b) an "unfiltered simulation path" claim (false); v35: a flat 30% bound fails on small grammars | R8, R7, M1 | [mem lalrpop-shared] |
| handlebars usage kh7fjpad | 8 Nov | FAIL (comprehensiveness 1/3) | only the `key_fits` case (`lookup obj 1` with key "1" not listed in missing); contested | R1 | [mem hbs-usage] |
| ropey longest_line | 13-15 Oct | flagged / FAIL | "insert path uses subtraction" (false positive); later "Light slice O(N), RSEnum size" (contested) | M1, R7 | [mem ropey-longest-line] |
| Passed with notes | Sep-Nov | PASS | itertools power_multiset (docs overclaim size_hint); figment-ci (Either loses the duplicate-field error kind; enum table ignores extra entries); lalrpop shared (single-start parsers changed, a magic 80% ratio, a duplicated module name) | Q6, R2/Q8, Q10 | `<RAW>/kh7bwvka…`, `kh7er36v…`, `kh7a5rcw….solutionQuality.json` |

Our own local sims found more real blockers per run than any single paid round: 7 on 21 Nov
(`…/stoolap-decimal/solq/fix-briefs/*VERDICT*.json`) and 8 must-fix items on 26 Nov (`…/v11/solqsim/JUDGE.md`). JUDGE
M7 there is the class r2 then blocked on; the M7 fix introduced the r2 bug (M3).

### 2.1 Backtest (26 Nov): would this procedure have flagged each failure BEFORE its paid run?

"Before" = the procedure as it stood on 26 Nov 14:55. "Now" = after this revision. **Run** = we re-ran the step on that
draft's real patch or a binary of that era; **walk** = we walked the procedure by hand (no base clone or binary left).
Binaries: `<SB>` = `/Users/shivam/olympus-work/tasks/stoolap-decimal/bin`; `stoolap-gold-rel15` reproduces r2 B1 exactly
(`IN (i, a)` false, `BETWEEN a AND i` false). No binary of the v11c (r3) or v10-v1 patches exists, so their behaviour
rows are walks.

| Failure | Before | Now: the step that flags it | How checked |
|---|---|---|---|
| r1 B1 2^63/2^64 FLOAT vs DECIMAL | Only through the template group written after r1 | `solq_metagen.py` `pair_transitive_eq[9223372036854775808]`, `[18446744073709551616]` are CONTRADICTION on `v11/bin/stoolap-gold-v11`, consistent on base | run |
| r1 B2 39-digit literal errors | Template only; L1 lists "max digits" | metagen `plain_vs_exp_lt[0.1234…(39 digits)]` and `[10^39]` CONTRADICTION on gold-v11; static inventory E18/E19 (the two new literal errors) need an L2 trigger | run |
| r1 B3 MODIFY COLUMN refused | L4 "MODIFY in each direction", if a lens tried INTEGER -> DECIMAL; docblocks show only `MODIFY COLUMN age FLOAT` (still works) | static inventory E20 "changing {from} to {to} is not supported" (from `refuse(&format!(` on a continued string literal); L2 must trigger it where base answered -> R2 | run (static on `v11/solution-v11.patch`); the message is gone from the v11b/v11c inventories (ids renumber per patch), where MODIFY was fixed |
| r1 B4 +8% cold filters | Bench row cold_f_gt (template); local ARM read about 1.10 on the FIXED code too, so the bench does not tell bad from good | static MUST_FIX `R5-hot-inline` on `pred_passes` (4 inline lines, `#[inline(always)]`, "THE FAST PATH"); INFO (out of line) on v11b/v11c | run |
| r2 B1 IN/BETWEEN/CASE mixed operands | Template group (written after r2); our r2-round sim tested only DECIMAL-only lists | metagen: 24 CONTRADICTION groups on `<SB>/stoolap-gold-rel15`, all `(a,i)`/`(a,f)` shapes of IN, NOT IN, BETWEEN, NOT BETWEEN, simple CASE; 0 on base | run |
| r3 PASS (false-alarm check) | Rule 5 made the ARM 1.10 f_gt reading BLOCKING with no way out: a false NO-GO | static: 0 MUST_FIX on `solution-v11c.patch`; structural clearance (4.1 rule 5) for ratios up to 1.15 when the hot fn is out of line; `solq_report.py` self-test gives GO | run (static, report); metagen on r3 is a walk (no binary) |
| v10 r1 index lost + test weakened | L5 EXPLAIN by hand; static gave only REVIEW (the removed line had no `assert`) | static MUST_FIX `R6-repo-test` on `tests/plan_cache/explain_test.rs:87`; `solq_metagen.py --explain-out` + `solq_diff.py --plan-words` gives PLAN_LOST when base's StorageFiltered/IndexScan/Index lines vanish | run (static on `bundle/solution-v1.patch`); PLAN_LOST is a walk (no v1 binary; on rel15, gold-rel and gold-v11 it reports none, as the platform did) |
| v10 r2 SUM(INTEGER) +27-37% | bench sum_i / mem_sum_i | same (bench); static gives REVIEW only (sum.rs has no hot marker) | walk |
| v10 r3 SUM(FLOAT) x86 spill | Q13 by hand; ARM bench and ARM asm both missed it | static `R5-copy-lost` K1 (`SumAccumulator` lost Copy) and F1 (`Option<Box<DecimalSum>>`); L6 must show every per-row loop works on a Copy value. v6 passed with the same derive change plus a Copy `PlainSum`, so it stays REVIEW | run (static on v3 and v6) |
| itertools kh74c0e5 `let _ = ….take()` | REVIEW `Q2-let-underscore` only; a clippy run likely passes | static MUST_FIX `Q2-let-underscore-drop`; it hits no passing draft (kh725c0v, kh7a5rcw use `let _ =` on Results) | run (all 24 view patches) |
| lalrpop kh752jk4 Accept span (FP, twice) | Rule 11 only if a lens guessed it | static inventory C1: `_ => None` swallows `SimulatedReduce::{Accept}` (enum read from the lalrpop tree) plus flag `M1-catch-all`; L7 writes the explicit arm with the invariant comment | run (inventory against `/Users/shivam/olympus-work/tasks/lalrpop-aotlex/base`) |
| glob rustfmt >100 columns | `solq_build.py` fmt gate; static Q1-width | same | walk |
| Figment interp `${café}` panic | L1 "Unicode" in a list | static inventory S* (str slices with computed bounds) + Appendix E5 | walk (no patch left) |
| Figment interp eager `$ref`, false cycles | L1 by judgement | Appendix E6 (reference-graph shapes) | walk |
| Figment strict wrappers, `MapDe::drop` | L1 "wrapper type" in a list | Appendix E5 (wrapper matrix), E8 (feature-off cost) | walk |
| grmtools 1.5x, lalrpop-shared 30% | L1 "quantitative promises" | static inventory D* (every sentence; universal ones marked) + Appendix E7 sweep | run (D5, D7, D8, D11, D12 marked on kh752jp1) |
| lalrpop-shared report lacks per-state users | L1 | Appendix E7 (an output sentence: every item it names must appear) | walk |
| handlebars `lookup obj 1` | L1 boundaries | Appendix E1 (keys spelled as numbers) | walk |
| ropey O(N) slice, enum size | L5 n vs 10n; layout pins | Appendix E9 (size_of report) | walk |

False-alarm checks on PASS verdicts: static on v11b and v11c gives 0 MUST_FIX. On grmtools kh752jp1 (real base clone)
it gives 0. The owned-discard rule hits none of the 21 non-failing view patches, and the R6 rule hits none of them. The
storage groups give 0 contradictions on gold-v11, rel15 and rel4. The one strictness choice: `R5-hot-inline` also fires
on v10 `bundle/solution-v6.patch`, which PASSED round 4 on 21 Nov with the same inline arm. v11 r1 blocked that exact
shape on 25-26 Nov with a measured +8% and a code experiment. Newer evidence wins, and the fix costs one helper fn.

### 2.2 Round 2 changes (26 Nov evening)

Round 1 caught 11 of 16 rows. Round 2 re-ran every row on the real patches and binaries that still exist. The F5 rows
(stoolap v11 SolQ r1: 4 blockers, r2: 1 blocker, r3: PASS) are the same as the first six rows of 2.1. They were re-run
and are still caught. Run = we ran the step on a real patch or binary; walk = no patch or binary is left.
Harness and outputs: the round-2 session scratchpad `train2/solq/` (`bt_static.py`, `bt_cases.tsv`, `bt-r1/`, `bt-r2/`,
`meta/`, `rpt/`). Each case is the static lens of round 1 (`bt-r1`) and of round 2 (`bt-r2`) on the same patch.

| Row | Round 1 | Round 2: what flags it | How checked |
|---|---|---|---|
| F5 r1 B1 2^63/2^64 FLOAT vs DECIMAL | caught | same: metagen `pair_transitive_eq/lt[9223372036854775808]` and `[18446744073709551616]` CONTRADICTION on `v11/bin/stoolap-gold-v11` (40 of 260 groups); base consistent in all 260 | run |
| F5 r1 B2 39-digit literal errors | caught | same: `plain_vs_exp_lt/eq` (39-digit fraction, 10^39) CONTRADICTION on gold-v11; static E18/E19 | run |
| F5 r1 B3 MODIFY into DECIMAL refused | caught | same: static E20 "changing {from} to {to} is not supported" on `solution-v11.patch`; gone on v11b/v11c | run |
| F5 r1 B4 +8% cold filters | caught | same: static MUST_FIX `R5-hot-inline` `table.rs:8817` (`pred_passes`) on v11; none on v11b/v11c. No perf was measured: there is no x86_64 bench here | run (static only) |
| F5 r2 B1 IN/BETWEEN/CASE with mixed operands | caught | same: all 24 contradictions on `bin/stoolap-gold-rel15` are IN, NOT IN, BETWEEN, NOT BETWEEN or simple-CASE groups | run |
| F5 r3 PASS (false-alarm check) | pass | pass: static 0 MUST_FIX on `solution-v11c.patch`; `solq_report.py` gives GO when every id is covered | run |
| v10 r3 SUM(FLOAT) x86 spill | **missed** (REVIEW only) | NEW static MUST_FIX `R5-copy-lost-take`: the type lost Copy AND a base copy `*x` is now `mem::take(x)`. It fires on `bundle/solution-v3.patch` and `-v4.patch` (`version_store.rs:622` add_led, `:647` sum_live_heads), the exact lines `solq/finding-3.md` names. It does not fire on v5, v6 (PASS), v11, v11b, v11c or the kh725c0v view | run |
| lalrpop kh752jk4 Accept span (FP, failed twice) | **missed** (REVIEW only) | NEW static MUST_FIX `M1-wildcard-one-variant`: `_ => None` on the 2-variant `SimulatedReduce` stands for `Accept` only (`state_machine.rs:699`). Remedy: an explicit arm plus an invariant comment (E10) | run (base `lalrpop-shared/audit-ref` @ 8abaee08) |
| handlebars kh7fjpad `lookup obj 1` | **missed** (walk) | NEW inventory N*: N1 = `helper_lookup.rs:52` `index.as_u64()?` on `hbs-usage/bundle/solution-v4.patch` (the patch that failed), so L1 must try a digit key on an object. The same patch also gets `M1-wildcard-one-variant` (`render.rs:194`, `Path::{Local}`) | run |
| Figment strict wrappers, Drop with strict off | **missed** (manual E5) | NEW inventory W1-W10 (serde shape matrix) on every patch that touches serde plumbing: W2 Either/untagged, W6 `HashMap<String, IgnoredAny>`, W7 `deny_unknown_fields` with 2+ keys, W8 alias, W10 feature off. NEW inventory X* + REVIEW `E8-drop-work` for a `fn drop` that loops with no early return (v30, v31c, v32 unguarded; v36 guarded) | run (static on 6 strict patches); whether gold fails each shape needs the harness: walk |
| Figment interp `${café}` panic, eager `$ref`, false cycles | **missed** | S* also matches `starts_with`, `strip_prefix`, `chars()` and `split_at`. `solq_report.py` now refuses GO when an S* verdict cites no existing repro file with a non-ASCII input. `$ref` laziness and cycles stay judgement (E6) | walk (no patch left); report rule self-tested |
| ropey Light slice O(N), RSEnum size | **missed** | NEW inventory Z* (a variant added to an existing enum: size_of base vs gold, E9). O(N) stays the L5 n vs 10n sweep | walk (no patch left) |
| F6 disk full (597 MB free, every heavy sim refused) | not handled | NEW `solq_disk.py`: free space, and every cargo `target/` dir under the task roots, biggest first, with the task's last change. `solq_build.py` runs it on its disk STOP. It never deletes | run (31.2 GB free now: it lists 41.1 GB in `stoolap-decimal/gold/target`) |
| The other round-1 rows (v10 r1, v10 r2, itertools, glob, grmtools/lalrpop-shared) | caught | same; static MUST_FIX sets are identical to round 1 on every case | run / walk as in 2.1 |

False alarms on PASS patches (all 13 with a base clone, plus 21 view patches with line rules only):
- New rules add no MUST_FIX on any patch that passed SolQ.
- Round 2 REMOVED a round-1 false alarm: `Q3-missing-docs` was MUST_FIX on six figment patches that passed (kh71dz50
  accepted, kh7er36v, strict v30, v31c, v36). The flagged items were in the private `mod de;` or were existing items with
  only an edited signature line. `missing_docs` does not reach them. The rule now gives REVIEW for an item in a private
  module that is not re-exported, and skips an edited declaration of an existing item.
- The figment base used here is a copy of the `figment-strict/repo` worktree (its git dir is gone), so the patches do not
  apply to it cleanly (INPUT flags). The enum and module lookups only need the files.

New rows that belong to other checks (F1 test-patch size, F2 macro shadowing, F3 TQ COPY gap, F4 RH runner shim, F7
local solver ban) are not SolQ rows. SolQ is not staled by a test edit ([mem stoolap-decimal], 26 Nov).

---

## 3. Local simulation procedure

### 3.0 Inputs and task layout (read-only unless marked)

| Path | What |
|---|---|
| `<T>/repo/` | pristine base clone at the base commit (must be clean) |
| `<T>/gold/` | gold worktree. Used only for the drift check; **the sim judges the frozen patch, never the worktree** |
| `<V>/solution-v<N>[x].patch` | the FROZEN solution patch that will be uploaded (sha256 in STATE) |
| `<V>/description-v<N>.txt` | the frozen description (what "stated behaviour" means) |
| `<V>/test-v<N>[x].patch`, `<V>/test-v<N>.sh`, `<V>/tests/` | hidden tests and test.sh (which tests VS reports; what hidden tests pin) |
| `<V>/Dockerfile-v<N>` | toolchain the platform image uses |
| `<V>/solq-r*.json`, `<RAW>/<draftId>.solutionQuality.json` | every earlier paid SolQ report |
| `<V>/solqsim/` | **writable**: this simulation (static/, prior/, build/, inputs/, out/, lens-*.md, verify-*.md, findings.json, JUDGE.md, report/) |
| `<V>/perf/` | **writable**: bench spec, scratch, results |
| `<V>/bin/` | **writable only through solq_build.py**: `<cli>-{base,gold}-{rel,dev}-<sha8>` |

### 3.1 Step 0: preflight (free, no lock)
1. `shasum -a 256 <V>/solution-v<N>.patch <V>/description-v<N>.txt` must match STATE.
2. `python3 -I <TK>/solq_disk.py --min-free-gb 25 --active <task dir name>`: at least 25 GB free for a big Rust repo
   (both sides, release + dev). Exit 2 = STOP: it lists every cargo `target/` dir under the task roots, biggest first.
   Put that list in the ASK to the lead (PLAYBOOK H-LOAD). Never delete anything yourself (F6, 26 Nov: 597 MB free).
3. `uptime`: the bench needs load average / cpus at or below 0.25. Everything else can run on a busy machine.
4. `ls /Users/shivam/olympus-work/.heavy.lock 2>/dev/null && cat /Users/shivam/olympus-work/.heavy.lock/owner`: who holds the lock.

### 3.2 Step 1: prior rounds (free)
```
python3 -I <TK>/solq_prior.py --vdir <V> --draft-id <draftId> --out <V>/solqsim/prior
```
`solq_prior.py` reads only top-level reports (`<V>/solq-r*.json`, the RAW file). Since 27 Nov most paid reports are
saved inside view dumps (`.dynamicChecks.solutionQuality.output`, e.g. `stoolap-decimal/v12/checks-solq-r4.json`,
`reviews/lalrpop-shared-v2/evidence/v18/hosted-quality-final.json`): extract each `output` object into
`<V>/solqsim/prior-in/` and pass the files with `--reports`, or that round is silently missing from the list.
`prior.md` lists every earlier item with its Input. Each blocking item must be re-run on the new binaries and marked
FIXED / STILL_PRESENT / NOT_APPLICABLE in findings.json (solq_report.py refuses GO otherwise). Add the previous local
sim's must-fix repros (`<V>/solqsim/scratch/judge/*` of the last round) to the same re-run list.

### 3.3 Step 2: static lens (free, no build)
```
python3 -I <TK>/solq_static.py --base <T>/repo --patch <V>/solution-v<N>.patch --desc <V>/description-v<N>.txt --gold <T>/gold --out <V>/solqsim/static
cp <V>/solqsim/static/areas.md <V>/solqsim/areas-review.md
```
- MUST_FIX flags are NO-GO: patch does not apply, gold drift (the patch post-image differs from gold), any changed or
  removed line of an existing repo test that is not a pure API adaptation (`R6-repo-test`), an ignored/skipped test,
  forbidden word, undocumented NEW pub item under `missing_docs` (REVIEW in a private module that is not re-exported),
  `let _ = <owned value>;` (`Q2-let-underscore-drop`), new-type code inline in a base `#[inline(always)]` fn under a
  hot/fast-path comment (`R5-hot-inline`), a type that lost Copy moved out with `mem::take`/`mem::replace` or cloned
  where base copied it (`R5-copy-lost-take`, v10 r3), and `_ =>` on a 2-variant enum (`M1-wildcard-one-variant`, kh752jk4).
- Every REVIEW flag goes to the code-review lens, which resolves it in its notes.
- `inventory.md` / `static.json` "inventory" is the **attack inventory**. Every id needs a verdict in findings.json
  `coverage` (ranges like `"E1-E26"` are allowed), and `solq_report.py` refuses GO until each has one:
  - D* every description sentence (L1; `universal` ones are tried at their hardest, R7);
  - E* every new error message (L2: trigger it in each context where base answered, R2; r1 B2 and B3 were E-ids);
  - H* base fns marked `#[inline(always)]` or commented hot/fast path that the patch edits (L6 bench case, or out of line);
  - K* types that lost `Copy`, and F* heap fields added to existing structs/enums (L6: per-row loops must stay on Copy data);
  - C* silent catch-alls with the variants they swallow (L1 builds an input per swallowed variant; L7 names them explicitly);
  - S* str slices with computed bounds (L1: non-ASCII input through each). The verdict must name the repro FILE, and
    that file must hold a non-ASCII input; `solq_report.py` checks it;
  - N* keys or path segments read as numbers (L1: the digit key on a map, the number on an array, and both cross cases);
  - W1-W10 the serde shape matrix, made when the patch touches serde plumbing (L1, Appendix E5);
  - X* `fn drop` that loops (L6/L7: with the feature off it must do no work, E8);
  - Z* a variant added to an existing enum (L7: `size_of` on base and gold, E9).
- `static.md` lists the repo gates (CI commands, toolchains, MSRV, crate lint attributes, features, rustfmt and clippy
  config, benches). Step 3 uses these exact gates.

### 3.4 Step 3: build and gates (HEAVY: lock, CARGO_BUILD_JOBS=2, nice, offline)
Dry run first, then the real run. The script takes and releases the lock itself.
```
python3 -I <TK>/solq_build.py --task-dir <T> --vdir <V> --patch <V>/solution-v<N>.patch --bins <cli> --profiles release,dev \
  --clippy-args "<CI clippy args, e.g. --all-targets --all-features -- -D warnings>" --clippy-toolchains stable,1.95.0 \
  --check-sets "<each extra CI feature set, ';'-separated>" --suite "<CI test command, e.g. cargo nextest run -P full --no-fail-fast>" --dry-run
```
- Library repos: pass `--harness <V>/solqsim/harness.rs` (base API only; it reads an input file and prints results),
  and `--gold-harness <V>/solqsim/gold_harness.rs` for the new API. Both are built as examples in the scratch exports.
- Outputs go to `<V>/solqsim/build/<sha8>/`: `BUILD.json` (patch sha, toolchains, binary shas) and `gates.json`
  (only what gold adds over base).
- If `--all-features` needs crates that are not cached offline, both sides fail the same way (PREEXISTING). Re-run
  with the CI feature list minus those features, and write the gap as a waiver.
- The MSRV toolchain may not be installed (stoolap needs 1.88; only 1.56, 1.57, 1.63, 1.95, stable and nightly are
  here). It is skipped and printed; record it as a waiver (residual risk). Never install anything (no network).
- If the repo suite takes over 60 minutes, run the P2P set VT uses plus `cargo test --lib`, and waive the rest with
  that reason. You may reuse M1 logs only if they were made on the same patch sha. The base-side clippy is still needed
  for the diff.
- stoolap example: a release build of one side took about 10 minutes (`/Users/shivam/olympus-work/tasks/stoolap-decimal/v11/gold-rel-build.log`).

### 3.5 Step 4: CONTEXT.md (free)
Write `<V>/solqsim/CONTEXT.md` from Appendix B: what SolQ blocks on (section 1.3 plus every earlier round), the
read-only file list, the binaries from BUILD.json with their shas, the run commands, and the hard rules for lenses.

### 3.6 Step 5: lenses (read-only, parallel where the harness allows; no cargo, no network)
Each lens writes `<V>/solqsim/lens-<name>.md` in the finding format of Appendix A and keeps its inputs under
`<V>/solqsim/inputs/<name>/` and outputs under `<V>/solqsim/out/<name>/`. Every claim needs the exact input and BOTH
outputs (base and gold) from the BUILD.json binaries, or file:line in both trees; anything else is "not verified".
Use the dev binaries for behaviour (they keep debug assertions) and the release binaries for timing.

| Lens | Covers | Tools |
|---|---|---|
| L1 conformance | R1, R7, R8, R9: every description sentence (inventory D*), on realistic inputs beyond the hidden tests: boundaries (0, negative, min/max, max digits, empty, Unicode, exactly vs not exactly representable) AND the code-derived boundaries of Appendix E1, every entry point the sentence covers (for SQL: VALUES, INSERT…SELECT, UPDATE, upsert, COPY CSV/JSON, CAST, DEFAULT, CTAS, views, prepared parameters, JSON output, FFI; for libraries: the wrapper matrix E5 and the graph shapes E6), every feature configuration. Quantitative and universal promises are swept where they are hardest (E7). One input per swallowed variant of every catch-all C*, and a non-ASCII input through every slice S*. | solq_diff.py --mode diff, gold harness |
| L2 regressions | R2, R10: a generated differential over every operator and every registry function, with old-type, new-type and mixed operands; every docs code block of the base (`solq_docblocks.py`) AND each block with the feature type substituted for the old type it names (E4: r1 B3's docs showed `MODIFY COLUMN age FLOAT`, the refusal was for DECIMAL); the repo's examples; for a CLI or compiler, the base's stdout/stderr notices and warnings on minimal inputs for each documented flag or annotation (lalrpop 28 Nov: the `#[LALR]` warning vanished); a trigger for every new error E* in each statement context (E2). Run in memory and on file DBs (setup, `PRAGMA CHECKPOINT`, reopen). Every NEW_ERRORS or DIFF row is a regression unless the description requires it; mark required ones `-- SOLQ-EXPECT: <sentence>`. A deliberate, well-worded refusal of something base accepted is still R2 (r1 B3). | solq_docblocks.py, solq_diff.py --mode diff |
| L3 metamorphic | R3, M3: equivalent forms must agree. MANDATORY: `solq_metagen.py` (every order of mixed-type operand lists for IN / NOT IN / BETWEEN / simple CASE / `=` forms, column-vs-literal pairs at the code-derived boundaries, plain vs exponent spelling; `--storage-out` for cold / hot / indexed on a file DB). Then `<TK>/meta-groups.sql.example` for hand-written shapes, and for every place in areas.md where the patch special-cases the feature in ONE path, the other paths as variants (write paths, read paths, set operations, derived tables, hot vs cold, before and after reopen, index vs no index). For a library, write the same groups as harness inputs (Appendix E3). | solq_metagen.py, solq_diff.py --mode meta |
| L4 lifecycle and persistence | R1, R2: hot vs cold, checkpoint, reopen, WAL replay, ALTER and MODIFY in each direction (from every old type into the feature type and back, and feature spec to feature spec), each with BOTH value sources: values stored in rows, and values sealed rows only get from a column DEFAULT added after a checkpoint (`ADD COLUMN ... DEFAULT 'abc'`, then MODIFY; r4 27 Nov), crash repair, snapshot and restore. For libraries: clone, drop, serialize and back, panic mid-operation (atomicity), threads where stated. | solq_diff.py with `-d file://{db}/db…`, `--keep-db` |
| L5 access paths and complexity | R4: `solq_metagen.py --explain-out` (EXPLAIN / EXPLAIN ANALYZE of the same SQL on an indexed feature column and an indexed old-type control, hot and cold: point reads, IN, ranges, PK reads with a feature-typed key, scalar and IN subqueries, filtered GROUP BY, joins), run with `solq_diff.py --mode diff --plan-words "<the access-path words base prints>"` (stoolap: `StorageFiltered,IndexScan,PkGet,PkKey,TopK,Index px_v,Index pf_v`). Every PLAN_LOST row is a finding. Run n and 10n to catch O(n^2). | solq_metagen.py, solq_diff.py --plan-words |
| L6 perf | R5, Q13: copy `<TK>/bench-spec.example.json` to `<V>/perf/solq-bench.json`. Non-feature cases are the repo's hottest old-type paths (benches/, BENCHMARKS.md, cold filters, SUM/AVG/GROUP BY, in memory and cold, with tombstones), one case through every hot fn H* the patch edits, and the feature-OFF configuration where the feature is optional (E8). Feature cases are the feature's main use case. Run under the lock on an idle machine (smoke first with `--smoke`). For each INVESTIGATE row, and for every BLOCKING row you want to clear structurally (4.1 rule 5), compare `solq_asm.py --cmp <base-rel> <gold-rel> '<fn>'` and name the cause; the causal experiment belongs to gold-engineer, in a scratch copy. For each K*/F* item, show that every per-row loop that holds the type works on a Copy value (the v6 `PlainSum` pattern), or it is MUST FIX: the x86 spill (v10 r3) does not show on ARM. | solq_bench.py, solq_asm.py |
| L7 code review | Q1-Q14, R6: walk `areas-review.md` and mark every hunk `[x]`; split it by file across several reviewers if large. Check: design (each rule implemented once), scope (unsafe, micro-optimisations, API beyond the description), dead code and unreachable error plumbing, docs and comments vs behaviour (run each changed docs claim), name collisions (grep), magic numbers, duplicated literals, changed output for configurations without the feature, layout pins and `size_of` of every type the patch changes (E9), new non-Copy or boxed fields in hot structs, structs passed by value into cold calls, gates.json items, every static REVIEW flag. Every catch-all C* on the feature path becomes explicit arms with a one-line invariant comment (Appendix E10). | static.md, inventory.md, gates.json, grep, both trees |

### 3.7 Step 6: skeptics (read-only)
Two independent skeptics per finding, each writing `<V>/solqsim/verify-<lens>.md`:
- re-run the exact repro on both binaries from BUILD.json;
- look for a description sentence that requires or justifies gold's behaviour, and check what base does;
- try to refute it (it is a false positive, base was already wrong, the description requires it, or a hidden test pins it);
- verdict CONFIRMED / ADJUSTED (with the corrected claim) / REFUTED, plus "would the reviewer try it": likely / possible / unlikely.

### 3.8 Step 7: judge
1. Re-run every CONFIRMED and ADJUSTED repro yourself. Classify it with section 4.1.
2. For each must-fix item, grep the hidden tests for an assert that pins the current gold behaviour (a test-impact note).
3. Write `<V>/solqsim/findings.json` (schema at the top of `<TK>/solq_report.py`) and `<V>/solqsim/JUDGE.md`. JUDGE.md
   holds: the verdict GO or FIX_FIRST; MUST FIX in priority order, each with repro, fix location (file:line fn) and
   test impact; cheap SHOULD FIX items; dropped items with reasons; the remaining risk; the predicted paid outcome.
   findings.json `coverage` gives every inventory id (D*, E*, H*, K*, F*, C*, S*) a one-line verdict with its repro
   path. Every CONTRADICTION meta group (`meta:<group>`) and every CRASH_GOLD / PLAN_LOST / NEW_ERRORS / DIFF row
   (`diff:<input file name>`) is covered by a finding's `covers` list or a `coverage` entry. A design-note class that
   a prior paid round rated non-blocking (rule 3) is covered by its not_blocking item.
4. Assemble the report:
```
python3 -I <TK>/solq_report.py --findings <V>/solqsim/findings.json --patch <V>/solution-v<N>.patch --out <V>/solqsim/report \
  --static <V>/solqsim/static/static.json --build <V>/solqsim/build/<sha8>/BUILD.json --gates <V>/solqsim/build/<sha8>/gates.json \
  --bench <V>/perf/bench-<date>/bench.json --prior <V>/solqsim/prior/prior.json --areas <V>/solqsim/areas-review.md \
  --meta <V>/solqsim/out/meta/meta.json <V>/solqsim/out/meta-file/meta.json \
  --diff <V>/solqsim/out/regressions/diff.json <V>/solqsim/out/explain/diff.json <V>/solqsim/out/errors/diff.json
```

### 3.9 Step 8: after fixes (gold-engineer fixes; the sim never edits gold)
- The fix closes the whole class, not only the reported input (M2). A new patch gets a new sha8.
- Re-run steps 0 to 7 on the new patch: static, build, the prior list (this round's must-fix items become prior items),
  every judge repro, the FULL metamorphic set (M3: r2's blocker came from a fix), the bench and the gates.
- For each fix, regenerate `solq_metagen.py` with the fixed construct's real operands. Every order of a list that MIXES
  the feature type with each old type, with the literal on the left and on the right. A repro that passes with
  same-type operands proves nothing about mixed lists: the r2-round fix passed `IN (d, e)` and broke `IN (i, a)`.
- Pay for SolQ only on a patch this sim marked GO (PLAYBOOK C4: "M7 says GO on the current gold, using the binaries
  built from the current patch").
- After a paid PASS, do not touch the solution for non-blocking notes: any edit re-stales VS, VF, SolQ and Scope (H-EDIT).

Typical time: build and gates 30 to 60 min (big repo), lenses 30 to 60 min in parallel, skeptics about 20 min, judge
about 15 min.

---

## 4. PASS criteria (simulate strictly: when in doubt, it blocks)

### 4.1 Classifying a confirmed finding

| # | If | Then |
|---|---|---|
| 1 | gold contradicts a description sentence on a realistic input (R1, R7, R8) | BLOCKING |
| 2 | base answered sensibly and gold errors or answers differently, and no description sentence requires it (R2). Differences the description requires (stated rounding, scale rendering, new errors it names) are not regressions; cite the sentence | BLOCKING |
| 3 | equivalent forms disagree on gold (R3) | BLOCKING, unless a prior PAID round already rated this same item non-blocking (then non-blocking and predicted to reappear; e.g. the r1-r3 design note on INSERT…SELECT UNION ALL) |
| 4 | a named access path is lost vs base on the same input, or a feature-path query is more than 3x slower than base (R4) | BLOCKING; 1.5x to 3x is a non-blocking note (Q7 style) |
| 5 | non-feature perf (R5): gold/base above 1.05 with the control within 0.97 to 1.03 | BLOCKING, with one exit that PLAYBOOK E-SolQ grants: on an arm64 host (bench.json `summary.proxy`), a row up to 1.15 is cleared by a `STRUCTURAL:` perf_explanations entry naming `fn=`, `base_loop=` and `gold_loop=` (len/stack/calls from `solq_asm.py --cmp`), when the new-type code in that fn is out of line (static H* INFO, no `R5-hot-inline` MUST_FIX) and no K*/F* item puts non-Copy state in its loop. `solq_report.py` enforces all of it and lists the clearance as residual risk. Above 1.15 nothing clears it (v10 r2 was +27-37%). Why: the out-of-line fix read ARM 1.10 on f_gt but 1.01 on the reviewer's x86_64 ([mem stoolap-decimal]), so without the exit the sim gives a false NO-GO on the patch that passed r3. A row measured only under a non-default configuration (env var, legacy backend) while the default path stays within 1.05 is a non-blocking note: lalrpop v23 passed on 29 Nov with +10% there (section 1, "29 Nov to 3 Dec calibration") |
| 6 | non-feature perf from 1.03 to 1.05, or the control NOISY | BLOCKING unless JUDGE explains it as PLAYBOOK E-SolQ allows (the asm shows no added per-element stack access or call in the loop AND the cause is understood, or an earlier paid SolQ measured the same code as fine). Local ARM is only a proxy for the reviewer's x86_64. The asm alone never clears an inlined arm: r1 B4's +8% came from code size in `pred_passes`, with no new stack access in the loop |
| 7 | a repo test edited, weakened or deleted (R6, static MUST_FIX `R6-repo-test`), a new suite failure (R10), or a panic (R9) | BLOCKING |
| 8 | a gold-only gate failure: fmt, clippy (stable or 1.95.0), doc, MSRV, a CI feature-set check (Q1-Q3) | Non-blocking on the platform today, **MUST FIX in the sim** (NO-GO): it is cheap, and the earlier reviewer failed tasks on it |
| 9 | Design, Scope, Practice, Conventions, Clutter (Q4-Q10, Q14) | non-blocking; fix in the same batch only if cheap and the hidden tests stay green; never after a paid PASS |
| 10 | a finding the skeptics REFUTED, or one that needs a description change | Drop it (refuted) / stop and ask the lead (description) |
| 11 | a probable reviewer false positive we foresee (M1) | Add a code comment stating the invariant at the spot the reviewer will read (PLAYBOOK E-SolQ remedy); not a NO-GO by itself, except the 2-variant wildcard of rule 15. For a silent catch-all C* on the feature path whose swallowed variants are unreachable, the remedy is explicit arms plus the comment (`SimulatedReduce::Accept => None, // Accept only reduces the synthesized start rule, whose action cannot fail`). Mark it `must_fix_in_sim` when the description makes a universal claim over those cases ("like any other input"), as on kh752jk4, which failed twice |
| 12 | `let _ = <owned value>;` (static `Q2-let-underscore-drop`) | MUST FIX in the sim: write `drop(...)` (itertools kh74c0e5 failed quality 1/3 on it) |
| 13 | a static `R5-hot-inline` (new-type body inline in a base `#[inline(always)]` hot fn) | MUST FIX in the sim: move it into a `#[cold] #[inline(never)]` helper, as r2/r3 did. Strict by choice: v10 v6 passed with the same shape on 21 Nov, v11 r1 blocked it on 25-26 Nov |
| 14 | a static `R5-copy-lost-take` (a type lost Copy and a base `*x` copy became `mem::take(x)`, `mem::replace` or `.clone()`) | MUST FIX in the sim: run the loop on a Copy value (v6 `PlainSum` with `take_plain`/`put_plain`) or keep the type Copy. Round 2 evidence: `solq/finding-3.md`, `bundle/solution-v3.patch`/`-v4.patch` vs v6 |
| 15 | a static `M1-wildcard-one-variant` (`_ =>` on a 2-variant enum) | MUST FIX in the sim: write the arm, with a one-line invariant comment if it cannot happen. This narrows rule 11 for this one shape. A catch-all that swallows 1-3 variants of a bigger enum stays REVIEW (grmtools `YaccKind` and stoolap `Value` passed with it) |

### 4.2 GO requires all of these (solq_report.py enforces each one)
- 0 blocking items in findings.json, and every blocking item from every earlier paid round, plus every must-fix of
  the last local round, is FIXED or NOT_APPLICABLE, each with its repro re-run on the current binaries.
- static.json has 0 MUST_FIX and was made from this patch sha.
- BUILD.json was made from this patch sha, and every binary the lenses used is listed in it with the same sha.
- gates.json: no gold-only failure, and no repo test that passes on base and fails on gold.
- bench.json: idle machine, not a smoke run, no BLOCKING row, and every INVESTIGATE or NOISY row explained in findings.json `perf_explanations`.
- `areas-review.md`: every changed hunk marked read.
- Every attack-inventory id has a `coverage` verdict, and every S* verdict cites an existing repro file that holds a
  non-ASCII input. Every CONTRADICTION group of each `--meta` file and every
  CRASH_GOLD / PLAN_LOST / NEW_ERRORS / DIFF row of each `--diff` file is covered by a finding. The meta files must
  include the `solq_metagen.py` output, and for a file-DB repo also its `--storage-out` and `--explain-out` runs.
- Round 2 (26 Nov, every v11 r1/r2 blocker was a base-vs-gold difference): at least one `--diff` file, made by
  `solq_diff.py` on binaries listed in BUILD.json of this patch (its `run.json` records each binary's sha256), and
  a `--meta` file whenever the description states an equivalence ("behave identically", "same as", "equivalent
  to"). Without them solq_report.py says NO-GO unless `waivers` names `diff` / `meta` with a reason.
  Non-SQL repo recipe: build a small example binary twice (against base and against gold, under the lock, as in
  3.4) that reads one input per file and prints the public API's answer, then
  `python3 -I TK/solutionQuality/solq_diff.py --base-cmd '<base example> {input}' --gold-cmd '<gold example> {input}'
  --inputs <V>/diff/ --out <V>/solqsim/out/diff`, with one input file per E* inventory id of static.json.
  Mark an input `-- SOLQ-EXPECT: <sentence id>` (or the file's comment syntax) only when the description requires
  the difference.
- Anything not simulated (MSRV toolchain missing, suite too long, no perf-sensitive path) is named in `waivers` with
  the reason; the report lists it as residual risk.
- No must_fix_in_sim item left open.
A GO predicts PASS, but the reviewer is an AI that finds new classes per round (M2), so JUDGE always states the residual risk.

---

## 5. Report format

`<V>/solqsim/report/report.json` has exactly the platform's shape (the self-test on solq-r2.json matched it key for
key), plus one extra top-level key `sim`:
```json
{
 "authorReport": {
  "blocking": [ {"fields": [ {"label": "Input", "value": "<exact SQL / call>"},
                             {"label": "Expected output", "value": "<what the description or base says, and why>"},
                             {"label": "Received", "value": "<gold's exact output>"},
                             {"label": "Why", "value": "<the description sentence, base behaviour, standard, or the patch's own convention>"},
                             {"label": "Suggested change", "value": "<file:line (fn): the fix>"} ],
                 "text": [] } ],
  "blockingTitle": "BLOCKING: 1 wrong output",
  "notBlocking": [ {"category": "Gate|Design|Scope|Practice|Conventions|Clutter",
                    "fields": [ {"label": "Suggested change", "value": "..."} ],
                    "text": ["..."], "where": "file:line (fn)"} ],
  "notBlockingTitle": "CODE QUALITY (not blocking)",
  "summary": "Found 1 blocking issue and 3 non-blocking issues."
 },
 "completed": true,
 "summary": "Found 1 blocking issue and 3 non-blocking issues.",
 "verdict": "FAIL",
 "sim": {"go": false, "line": "NO-GO: 1 blocking item; ...", "reasons": ["..."], "patch_sha256": "...", "predicted": "...",
         "waivers": {}, "refuted": [], "prior": [], "build": {}, "bench": {}, "gates": {}}
}
```
`report.md` shows the same items (blocking first, each with its five fields and the sim's rubric id, lens, skeptic
verdicts, likelihood and repro path), then the simulation checks (prior items, bench rows, waivers, refuted items, the
predicted paid outcome). Its LAST line is exactly `GO` or `NO-GO: <reason>; <reason>; …`.

The task comment (one per run):
`SOLQ-SIM r<k> <task> v<N> patch <sha8>: GO|NO-GO. Blocking <n>, must-fix <m>, non-blocking <j>. Predicted paid SolQ:
PASS|FAIL (<likely|possible>). Residual risk: <one line>. Files: <V>/solqsim/JUDGE.md, <V>/solqsim/report/report.md.
Binaries: <base sha8>/<gold sha8>.`

---

## Appendix A: lens brief (give each lens subagent CONTEXT.md plus this)
"You are SolQ lens <L>. Read `<V>/solqsim/CONTEXT.md` and CHECK.md section 1.3. You are READ-ONLY: no cargo, no network,
no edits outside `<V>/solqsim/inputs/<L>/`, `<V>/solqsim/out/<L>/` and `<V>/solqsim/lens-<L>.md`. Run every input on
BOTH binaries listed in CONTEXT.md (dev for behaviour, release for timing). Report at most the 10 strongest findings,
strongest first, each as:
`### <L>-<n> <BLOCKING|NON_BLOCKING|NOT_AN_ISSUE> (<rubric id>; reviewer would try it: likely|possible|unlikely)`
`- Input:` exact input (path of the repro file) · `- Base:` exact output · `- Gold:` exact output ·
`- Expected:` and why (the description sentence quoted, the base behaviour, the standard, or the patch's own convention) ·
`- Suggested change:` file:line (fn) in gold · `- Class:` the other inputs of the same class you tried, and their results.
A regression counts only if base gives a sensible answer and the description does not require the difference. Close
the whole class: when one input fails, try its neighbours (other write paths, other operators, other types, hot/cold)."

## Appendix B: CONTEXT.md template
```
# <task> v<N> SolQ sim r<k>: shared context
What SolQ blocks on: CHECK.md 1.3 (R1-R10), plus these earlier paid items: <list from prior.md with status>.
DESCRIPTION (read it whole): <V>/description-v<N>.txt  sha256 <...>
PATCH judged: <V>/solution-v<N>.patch sha256 <...> (<n> files, +<a> -<d>); changed areas: <V>/solqsim/areas-review.md
GOLD source (patch applied, read-only): <T>/gold (drift check: <clean | list>)   BASE source: <T>/repo @ <commit>
BINARIES (from BUILD.json): base-dev <path> <sha8>, gold-dev <path> <sha8>, base-rel <path>, gold-rel <path>
Run: <cli> -q -d memory:// -f file.sql ; file DB: -d file://<scratch>/db?sync_mode=none ; seal: PRAGMA CHECKPOINT;
Hidden tests (what is already pinned): <V>/tests/<file>  ; test.sh: <V>/test-v<N>.sh
Differences the description REQUIRES (not regressions): <list, each with its sentence>
Hard rules: read-only; no cargo; no network; scratch only under <V>/solqsim/{inputs,out}/<lens>/; every claim = exact
input + both outputs; prefer few strong findings; close the whole class.
```

## Appendix C: toolkit (`/Users/shivam/Paperclip/olympus/team/toolkit/solutionQuality/`, usage at the top of each file)

| File | Step | Heavy? |
|---|---|---|
| `solq_prior.py` | 1: earlier paid reports (both formats) into a re-verify checklist | no |
| `solq_static.py` | 2: patch-vs-gold drift, repo-test edits, hygiene, gates discovery, layout pins, changed areas, attack inventory (`inventory.md`) | no |
| `solq_build.py` | 3: exports base and base+patch, runs the gates on both sides (gold-only diff), suite, builds CLIs or harnesses | YES (lock) |
| `solq_docblocks.py` | 5/L2: docs code blocks as differential inputs | no |
| `solq_diff.py` | 5/L1-L5: `--mode diff` (base vs gold; `--plan-words` gives PLAN_LOST) and `--mode meta` (equivalence groups) | light |
| `solq_metagen.py` | 5/L3, L5: generated metamorphic groups (every order of mixed-type operand lists, boundary pairs, plain vs exponent), `--storage-out` (cold/hot/indexed), `--explain-out` (access paths) | no (text only) |
| `meta-groups.sql.example` | 5/L3: metamorphic group template (the r1/r2 shapes) | - |
| `bench-spec.example.json`, `bench-setup.stoolap.sql` | 5/L6: bench template (the r1 and v10 workloads) | - |
| `solq_bench.py` | 5/L6: interleaved release bench with a base-vs-base control and an idle guard | YES (lock) |
| `solq_asm.py` | 5/L6: loop-body stack accesses and calls, base vs gold | no |
| `solq_report.py` | 7: platform-shaped report.json + report.md + GO/NO-GO; enforces inventory coverage, `--meta`/`--diff` accounting, the S* non-ASCII repro and the structural perf clearance | no |
| `solq_disk.py` | 0: free space; on STOP it lists every cargo `target/` dir, biggest first (never deletes) | no |

## Appendix D: self-test of the toolkit on historical stoolap builds (26 Nov, read-only, scratch outputs)
- `solq_diff.py --mode meta` with `meta-groups.sql.example`:
  - on the r1-era gold binary (`v11/bin/stoolap-gold-v11`) it flagged column vs literal transitivity (the r1 B1
    class), plain digits vs exponent (the r1 B2 class), simple vs searched CASE (the r2 B1 class) and the write-path
    design note, with the same `12345678901234568.00` the platform printed;
  - on `stoolap-gold-v11b` (built at 00:10, before the final v11b patch that r2 judged) the transitivity and spelling
    groups were consistent (r1 B1 and B2 fixed). The CASE group and the design note still flagged. Paid r2 then
    blocked on the CASE/IN/BETWEEN class and repeated the design note as non-blocking.
- An equality-vs-IN group reproduced JUDGE M7 on v11b (`= d` false, `IN (d)` true).
- `solq_static.py` on v11c (the patch that passed r3): 0 MUST_FIX, no drift. On the stale v11 patch it gave 19 MUST_FIX
  drift files.
- `solq_docblocks.py` pulled 757 SQL blocks from 84 base docs pages, including the `MODIFY COLUMN` usage r1 B3 cited.
- `solq_report.py`, fed the r2 items, produced report.json identical in shape to `v11/solq-r2.json`, with the same
  titles and summary text.
- `solq_bench.py` refused to run at load 10.6 on 10 cpus. Its smoke run showed control/base 1.256, which is why the control arm exists.
- `solq_asm.py --cmp` on `bin/stoolap-base-rel` vs `bin/stoolap-gold-rel15` `sum_live_heads`: the innermost loop has no
  stack accesses on either side.
- Backtest of this revision (26 Nov afternoon, read-only, outputs in a session scratchpad):
  - `solq_static.py` on `stoolap-decimal/repo` @ 07b17f45 with the v11 description. `v11/solution-v11.patch` (r1):
    MUST_FIX `R5-hot-inline` `src/storage/volume/table.rs:8817` (`pred_passes`), and inventory E18/E19/E20 (the r1 B2
    and B3 messages). `solution-v11b.patch` (r2) and `solution-v11c.patch` (r3): 0 MUST_FIX, `pred_passes` INFO (out
    of line). `bundle/solution-v1.patch`: MUST_FIX `R6-repo-test` `tests/plan_cache/explain_test.rs:87`. `bundle/solution-v3.patch`:
    `R5-copy-lost` K1 `SumAccumulator`. On grmtools `tasks/grm-scout/repo` @ 8ce095a with kh752jp1: 0 MUST_FIX.
  - `solq_metagen.py` defaults (260 groups) through `solq_diff.py --mode meta` against `bin/stoolap-base-rel`:
    24 contradictions on `bin/stoolap-gold-rel15` (all the r2 B1 shapes), 40 on `v11/bin/stoolap-gold-v11` (r1 B1, r1 B2,
    the JUDGE M7 left-literal class), 30 on `bin/stoolap-gold-rel14`. Base is consistent in every group. `--storage-out`
    (file DB, 37 groups): 0 on gold-v11, rel15 and rel4.
  - `--explain-out` + `--plan-words "StorageFiltered,IndexScan,PkGet,PkKey,TopK,Index px_v,Index pf_v"`: no PLAN_LOST
    on rel15, `bin/stoolap-gold-rel` (21 Nov) or gold-v11, which matches the platform (no R4 blocker after v10 r1).
  - `solq_report.py` on synthetic findings: uncovered inventory and meta groups give NO-GO. All covered plus an ARM
    1.10 BLOCKING row with a STRUCTURAL entry gives GO. The same at 1.27, or with the r1 static (`R5-hot-inline`),
    stays NO-GO.

## Appendix E: attack recipes (each is named by a lens row in 3.6; every one comes from a paid failure)

**E1 Code-derived boundaries (R1, R3).** Grep the patch for its own range guards and constants (`i64::MAX/MIN`,
`u64::MAX`, `i128`, `f64::MAX`, `2^53`, `MAX_PRECISION`, `38`, `1e38`, `whole_i64`, `try_from`, `as i64`, `checked_*`,
`is_finite`, `len() >`, `MAX_*`). For each one, test boundary-1, boundary and boundary+1, plus the next power of two,
through every operand path: column, plain literal, exponent literal, parameter, join key, index key, CAST target,
DEFAULT, aggregate input. For SQL, pass them to `solq_metagen.py --pair/--far/--probe`. Also try keys spelled as
numbers, empty, dotted or Unicode. Evidence: r1 B1 (`from_f64` was exact only inside the i64 range, so 2^63 and 2^64
failed), JUDGE M4 (1e38) and M5 (exponent 1e30), [mem hbs-usage] (`lookup obj 1`).

**E2 New-error triggers (R2).** For every inventory E*, write the shortest statement that reaches it. Then put the same
value in every context where base accepts it: a comparison operand (`=`, `<`, IN, BETWEEN, CASE), WHERE, the SELECT
list, INSERT VALUES, INSERT…SELECT, UPDATE SET, ALTER/MODIFY COLUMN, CAST, DEFAULT, CTAS, COPY and a prepared parameter.
Files go in `<V>/solqsim/inputs/errors/`; run them with `solq_diff.py --mode diff` into `out/errors/`. NEW_ERRORS where
base answered, with no description sentence naming that error in that context, is R2 BLOCKING. A sentence that names
the error for a RESULT ("a result that needs more than 38 digits") does not cover a comparison, which produces no
result (r1 B2 "Why"). Evidence: r1 B2, B3.

**E3 Metamorphic groups for libraries (R3).** Use a harness that reads groups from a file and prints one line per
variant. Write as groups:
- two API spellings of one question: a method vs its composition, `rev()` vs a `next_back` loop;
- every order of a builder's calls;
- clone vs original;
- `T` vs `Option<T>`, `Box<T>` and `&T`;
- serialize-then-deserialize vs direct;
- feature on vs off for feature-free input;
- one call vs split calls (insert then slice vs slice then insert);
- every order of mixed-type arguments.

The SQL version is `solq_metagen.py`.

**E4 Docs type substitution (R2).** For every docs block that names an old type in DDL or CAST (`MODIFY COLUMN x FLOAT`,
`CAST(x AS INTEGER)`, `CREATE TABLE … (x FLOAT)`), make a copy with the feature type substituted, e.g.
`sed -E 's/\b(FLOAT|INTEGER|TEXT)\b/DECIMAL(10,2)/'` on the `solq_docblocks.py` outputs. Run both copies through the
diff. Evidence: r1 B3. The docs showed `ALTER TABLE users MODIFY COLUMN age FLOAT;`, which still worked, and the
reviewer carried that documented usage over to DECIMAL, which gold refused.

**E5 Library wrapper matrix (R8, R9).** Cross each sentence's subject with each wrapper:
- `Option<T>`, `Box<T>`, `&T`, `Vec<T>`;
- `HashMap<String, T>`, `BTreeMap`, tuples, newtypes;
- enums: externally, internally and adjacently tagged, and untagged;
- serde attributes: `#[serde(flatten)]`, alias, rename, default, `deny_unknown_fields`, `IgnoredAny`;
- Either-like fallbacks, nesting three deep;
- every value source (file, env, serialized, merged or joined).

Static lists these shapes as W1-W10 when the patch touches serde plumbing (Round 2), so each needs a verdict.
Send a non-ASCII value (é, an emoji, a combining mark) through every inventory S*, and cite the repro file. Evidence: [mem figment-strict]
(Either inner keys, `HashMap<String, IgnoredAny>`, `deny_unknown_fields` reporting only the first key, untagged) and
[mem figment-interp-v3] (`${café}` panic).

**E6 Reference and graph shapes (R1).** For features with references, includes, links or inheritance, test:
- chains of length 1, 2 and 3;
- a diamond (two paths to one target);
- a self reference, and a parent or ancestor reference;
- a sibling reference;
- a bad reference next to a good key: reading the good key must not touch the bad one;
- shared state between siblings (it must not create a false cycle).

Evidence: [mem figment-interp-v3] (eager transitive `$ref`; a false cycle from a shared `tables` vec; site `$ref`
defaults).

**E7 Quantitative and output promises (R7, R8).** For every D* with a number, ratio, bound or universal word, sweep a
family of inputs:
- the smallest (1 element or rule);
- many small ones, and a few large ones;
- degenerate ones (empty, all equal);
- the fixture's size times 10.

Compute gold's metric for each and report the worst; any violation is R7. For an output sentence ("the report
shows …"), every item it names must appear in gold's output for an input where it applies. Evidence:
[mem grmtools-multistart] (1.5x), [mem lalrpop-shared] (flat 30%, gold 1.39-1.46 on small grammars; the report lacked
per-state users).

**E8 Feature-off cost (R5, Q7).** If the feature is a flag, mode or option, run the base workload with it OFF on gold
and base. The output must be identical byte for byte, and gold must do no extra work: no new pass over the data, no
`Drop` that iterates, no allocation per item. Bench it as a non_feature case. Static lists every `fn drop` that loops as X* (REVIEW `E8-drop-work` when no early
return comes before the loop). Evidence: [mem figment-strict]
(`MapDe::drop` iterated the leftovers when strict was off), solq-r2.json N2 (MODIFY rescaled every DECIMAL column).

**E9 Size and layout (Q13).** For every type the patch adds a field or variant to (F* and the rest in areas.md), print
`size_of` and `align_of` on base and gold, through the harness or a scratch test in gold-engineer's copy. Growth of a
hot or public value type is a finding. Static lists every variant added to an existing enum as Z* (Round 2). Evidence: [mem ropey-longest-line] (RSEnum size), [mem solq-sim-before-paid]
(the CompiledAggregate 64 B pin).

**E10 Catch-all audit (R8, M1).** For each C*, take the swallowed variants that static lists and decide, per variant,
whether it can reach the arm while the feature is active. If it can, build that input (a wrong answer is R8). If it
cannot, replace the catch-all with explicit arms and a one-line invariant comment. Evidence: `<RAW>/kh752jk4….solutionQuality.json`
and [mem lalrpop-recovery]. Round 2: `_ =>` on a 2-variant enum is a static MUST_FIX (`M1-wildcard-one-variant`, rule 15).

**E11 Hot functions (R5).** For each H*:
- MUST_FIX: move the new code out of line into a `#[cold] #[inline(never)]` helper.
- REVIEW, either:
  - add a bench case through the function on old types (L6); or
  - show both of these: the added code sits behind a type check that old types never pass, and
    `solq_asm.py --cmp` shows the innermost loop's length unchanged within 2 instructions, with no new stack access
    or call.

Evidence: solq-r1.json B4, `…/solq/finding-2.md`, `…/solq/finding-3.md`.

**Appendix D addendum: Round 2 backtest (26 Nov evening, read-only, session scratchpad `train2/solq/`).**
- `python3 -I bt_static.py <toolkit dir> <out>` runs `solq_static.py` on every case of `bt_cases.tsv` (stoolap bundle
  v1-v6, v11, v11b, v11c; lalrpop kh752jk4 and kh7a5rcw on `lalrpop-shared/audit-ref`; grmtools on `grm-scout/repo`;
  handlebars v4 and the kh7fjpad view on `hbs-usage/local/base`; figment views and strict v30, v31c, v32, v36 on a copy
  of `figment-strict/repo`) and on the other 18 view patches with an empty base. It ran once with the round-1 toolkit
  copy and once with this one; only the rows in 2.2 changed.
- `solq_metagen.py` defaults (260 groups) + `solq_diff.py --mode meta` vs `bin/stoolap-base-rel`: 40 contradictions on
  `v11/bin/stoolap-gold-v11`, 24 on `bin/stoolap-gold-rel15`, 30 on `v11/bin/stoolap-gold-v11b`; base consistent in all
  260 groups (same numbers as round 1).
- `solq_report.py` self-test on the v11c static: an S* verdict with no file, or with an ASCII-only file, gives NO-GO; with
  a file holding `${café}` it gives GO. Leaving Z* or W* ids out gives NO-GO.
- `solq_disk.py --always-list`: 31.2 GB free, lists 9 target dirs (41.1 GB in `stoolap-decimal/gold/target`); exit 2 when
  the limit is above the free space.
- The base clones show 0 changed files after all runs.
