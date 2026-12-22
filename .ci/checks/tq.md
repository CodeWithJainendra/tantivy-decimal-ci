# Test Quality (verifyFairness): what it judges and how to simulate it locally

Version 2, 2026-11-26 (version 1 backtested against every real TQ failure; section 2.1 lists what v1 missed and
what v2 changed). Check key `verifyFairness` ("Test Quality", TQ). Cost 12 tokens, Step 3 (after VT/VS/VF/TPQ
and SolQ/RH) [MEM/olympus-new-rules-2026-11-17.md]. A test-patch edit re-stales prechecks, Scope, TPQ, VT/VS/VF,
RH and TQ, so one missed gap costs about 24 tokens a round [MEM/olympus-tq-sim-before-paid.md]. This file is the
method; `AGENTS.md` next to it is how a Paperclip agent runs it.

Path prefixes used below:
- `RAW/` = `/Users/shivam/Paperclip/olympus/team/calibration/raw/` (platform output, one file per draft and check)
- `MEM/` = `/Users/shivam/.claude/projects/-Users-shivam-Library-Application-Support-Claude-scratch-workspaces-5c68c590-12bf-48a7-b068-2c72e9689837-b2f54deb-cf1b-42ca-bdbe-bf49fb885ef8-scratch-2026-09-29-ee6f56/memory/`
- `V11/` = `/Users/shivam/olympus-work/tasks/stoolap-decimal/v11/` (worked example, read-only)
- `KIT/` = `/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/`
- `<T>` = `/Users/shivam/olympus-work/tasks/<task>`, `<V>` = `<T>/v<N>`, `<k>` = the sim round number.

Draft ids: kh725c0v = stoolap DECIMAL, kh7a5rcw = lalrpop shared parser, kh7fjpada = handlebars usage,
kh77e9a4 = pygments incremental lexer, kh752jk4 = lalrpop fallible actions, kh752jp1 = grmtools multi-start,
kh73r58c = bytes varints, kh74c0e5 = itertools sorted_incremental, kh7bwvka = itertools multisets,
kh7d4nw2 = ndarray roll, kh7er36v = Figment case-insensitive, kh71dz50 = Figment strict, kh70gw72 = bumpalo,
kh71tkea = num-bigint roots, kh76ht1b = hashbrown inserts.

---

## 0. The short version

1. TQ reads the prompt, splits it into requirements, maps every hidden test to them, and since 17/11 it
   **blocks on any stated requirement that no test would catch**, on tests weaker than the prompt, and on
   asserts that pin something the prompt does not state.
2. It thinks in **concrete wrong implementations**: every blocker says "A <component> that <does X wrong> still
   passes every test" [RAW/kh725c0vwxffy683mckhbxxnq18jkx3y.verifyFairness.json].
3. It **runs code**: it quoted base's own error for the COPY case and ran the repo's `cargo fmt --check` and
   clippy on the test files [RAW/kh725c0v...verifyFairness.json] [RAW/kh7a5rcw04brmsw3g5kwzyw5258h2ft1.verifyFairness.json].
4. It reports **one or a few gaps per run**, so a task with N holes burns N paid rounds unless all N are fixed
   before the first run (lalrpop-shared: 3 rounds, one gap each; stoolap: 7 rounds by 26 Nov and about 20
   failed rounds by its 2 Dec pass, row 14)
   [MEM/olympus-lalrpop-shared.md] [MEM/olympus-stoolap-decimal.md].
5. Our sims missed gaps for two reasons only: they **dropped a stated gap because agents or gold already behaved
   correctly** (stoolap v11 COPY) or **because it looked low-plausibility** (stoolap window frames). The
   simulator below forbids both: a cell is covered only by an assert, never by good behaviour.
6. (v2, from the backtest in 2.1) The rest of the misses had no mechanical input: an unfair assert no scan
   surfaced (pygments, hbs, grmtools), an axis the catalogue lacked (aggregates, depth, implicit conversion), a
   threshold nobody looked up (400 rows). v2 adds the inputs: `latitude.tsv` / `lists.tsv`, numeric and layout
   pins, helper-to-test mapping, a per-test fairness table checked by `tq_report.py`, `gold-scan.tsv` /
   `base-thresholds.tsv`, must-pass `--allowed` alternatives, `--agent` fails, changed-line coverage
   (`tq_cover.sh`), and line-checked matrix cells (`tq_matrix.py check --hidden`).
7. (Round 2, 2026-11-26, section 2.2) Three scripts now make the common misses mechanical. Run
   `KIT/tq_static.sh` after EVERY edit of a hidden test file. It runs `tq_gen.py` (description clause x path x
   input class matrix, with a MISSING cell = predicted paid FAIL), `tq_latpins.py` (asserts that pin a value the
   prompt leaves free), the bare std macro scan (now with `include!`), the per-file hunk size and the
   `include!` file check. One fix must never cause the next failure again (stoolap F1 -> F2).

---

## 1. What the platform check judges

### 1.1 Two output formats (the newer one decides)

| Era | Seen on | Shape | Verdict rule | Evidence |
|---|---|---|---|---|
| Legacy, before the 17/11 update | 2026-08-19 .. 2026-11-10 (13 drafts) | `taskSummary`, `requirements[]` {requirement, sourceQuote, covered yes/partial/no, coveringTests}, `tests[]` {name, verifies, fairness, concerns, evidence, qualityCheck}, `coverageSuggestions[]` {area, gapKind, requirement, sourceIfAdded, suggestion}, `overall`, `unfairTestCount` | FAIL iff `unfairTestCount > 0`; coverage was advisory (kh752jk4 PASSED with 3 requirements covered "no") | RAW/kh752jk4m0a8nc3kgeearq3vas8h395y.verifyFairness.json, RAW/kh77e9a4xgfhtt1pzmgx25n7pn8cj2k5.verifyFairness.json |
| Current (authorReport) | 2026-11-21 lalrpop-shared PASS, 2026-11-26 stoolap FAIL | `authorReport.blocking[]` {text: [gap, wrong implementation], fields: Why, Suggested change}; `authorReport.notBlocking[]` {category Gate/Clutter/Conventions/Scope, where, text, Suggested change}; `summary` "Found N blocking fairness issue(s) and M non-blocking." | FAIL iff N >= 1. Non-blocking never fails it. Runtime 10-15 min (624 s, 866 s) | RAW/kh7a5rcw04brmsw3g5kwzyw5258h2ft1.verifyFairness.json, RAW/kh725c0vwxffy683mckhbxxnq18jkx3y.verifyFairness.json, V11/tq-r1.json |

The 17/11 rules made coverage gaps blocking ("Coverage gaps now block") [MEM/olympus-new-rules-2026-11-17.md].
The legacy `requirements` and `coverageSuggestions` lists are therefore the best catalogue of what the current
check calls a blocker: every legacy "no", "partial", `untested`, `single_point` or `not_discriminating` row on a
prompt-stated requirement is a blocker today. That is how the simulator treats them.

### 1.2 How it reasons (observed in the outputs)

1. **Requirements from the prompt, each with a verbatim source quote** (15 rows for hbs, 19 for Figment strict)
   [RAW/kh7fjpada47pwsmve34cextjcn8hhvj3.verifyFairness.json] [RAW/kh71dz503qg3m18ray4z3y5g5d8gdtv9.verifyFairness.json].
   A sentence that names several paths becomes several obligations: stoolap's "Inserts, updates, copy and
   parameters" made COPY its own obligation [RAW/kh725c0v...verifyFairness.json].
2. **Every test is labelled** with a fairness class: Prompt-stated (383), Repo-discoverable (33, always with a
   base file:line), Standard external semantics (7), Not fair (15), and concern tags `overfit_single_point`,
   `internal_coupling`, `brittle_message_matching`, `environment_assumption` (counts over all 13 legacy files in RAW/).
3. **Coverage per requirement**, with gap kinds `untested` (no test references it), `single_point` (one fixture,
   size, key or variant), `not_discriminating` (tests touch it but a wrong implementation passes).
4. **A concrete wrong implementation for each gap**, for example "An implementation that preflights only u32 and
   i64 currently passes" [RAW/kh73r58cxdpve40skqm93rrebx8faahh.verifyFairness.json] or "A COPY reader that
   converts DECIMAL fields with a lenient parse ... still passes every test" [RAW/kh725c0v...verifyFairness.json].
5. **Grounding against base by running it**: "Before the change COPY already refused a CSV field that is not a
   number" with base's exact error text, so a lenient COPY is "both a regression and a breach of the stated rule"
   [RAW/kh725c0v...verifyFairness.json].
6. **What the tests DO cover is listed next to the gap** ("The tests check non-numbers only through INSERT
   VALUES, CAST, upsert SET and NaN/inf FLOAT values or parameters") [same file]. Covering a rule on other paths
   never covers the missing one.
7. **A precise fix**: the host test fn, the exact inputs, the asserts and the atomicity check ("assert each COPY
   returns an error and leaves the table empty") [same file].
8. **Repo conventions and CI**: it reads `.github/workflows`, runs `cargo fmt --all -- --check` and clippy with the
   test files added (41 "Diff in" hunks; `clippy::nonminimal_bool`), counts table names (128 of 210), and compares
   with existing tests by file:line [RAW/kh7a5rcw...verifyFairness.json] [RAW/kh725c0v...verifyFairness.json].

### Verify the oracle independently

The [Olympus process guide](https://shipd.ai/quests/olympus/docs/process) says Test Quality follows a passing Solution Quality check and reviews the hidden tests in the test environment without access to the reference patch. Check every stated requirement for both an incorrect implementation that escapes and a valid implementation the assertions might reject. Where the task says to preserve behavior, derive expected values or diagnostics from the pinned repo or an independent compatible oracle. Two modes of the candidate can share the same bug. Compare structured data, such as a parse-error variant, its location and its expected-token set, so incidental collection order cannot cause an unfair failure. Test user-visible switches via their effects rather than emitted names or private implementation layout. Report actual assertion outcomes separately from build errors and static review.

### 1.3 Blocking rubric

| # | Item | When it blocks | Evidence |
|---|---|---|---|
| R1 | Stated requirement with no discriminating assert (`untested`) | Any prompt-stated promise for which no assert fails a plausible wrong implementation. Real cases: COPY of non-numbers; CTAS over UNION ALL/CASE of two scales; DECIMAL->INTEGER column write; sealed index; window RANGE frames; SUM(a*1.5) vs SUM(a*1.50) | RAW/kh725c0v...verifyFairness.json; MEM/olympus-stoolap-decimal.md (TQ r4, r6); MEM/olympus-tq-sim-before-paid.md (11-21 rounds); legacy `untested` rows in RAW/kh752jk4...json, RAW/kh73r58c...json, RAW/kh7d4nw26qh2txxx144bgkqbdh8f3f6n.verifyFairness.json, RAW/kh7er36v5ckf0fbbthv263nfnh8gxpv2.verifyFairness.json |
| R2 | Rule tested on some named paths but not on another (path x input-class matrix) | The prompt names or implies several entry points (write paths, API variants, readers, parser kinds) and one cell of path x stated input class has no assert. Strongest when base already enforced the rule on that path (a regression) | RAW/kh725c0v...verifyFairness.json ("names copy among the write paths"); RAW/kh73r58c...json (atomic writes only for u32/i64; `try_get_var_i64` never called); RAW/kh752jp1hv9z5djheyv4kka17n8h9hk9.verifyFairness.json (default `parse` not in every action kind) |
| R3 | `single_point`: one fixture, one size, one key, one count | A fixture-specific implementation passes: threshold and representation boundaries (64+ terminals, exactly 64 terminals), configs (no_std/alloc), only two of N starts, only `port`/`PORT`, persistence below the row count that reaches on-disk paths (400+ rows for the sealed index) | MEM/olympus-lalrpop-shared.md (2026-11-20, three one-gap rounds); MEM/olympus-tq-sim-before-paid.md; RAW/kh752jp1...json; RAW/kh7er36v...json; RAW/kh7bwvkagax008t08ns5rdrm0h8f5gx3.verifyFairness.json |
| R4 | `not_discriminating`: asserts exist but a plausible wrong implementation still passes | Values that come out right through the wrong mechanism (an f64 detour gives the same digits), one traversal direction only, one conflict depth (a conflict 3 tokens deep), a bound checked only where a looser bound also passes. Includes an assert weaker than its own comment | MEM/olympus-lalrpop-shared.md (v32 coverage gap); RAW/kh74c0e5a95tbnp3ex7e2060jn8f43p8.verifyFairness.json; RAW/kh70gw72drp5aex08nc7w27d558fb31x.verifyFairness.json; V11/tqsim/JUDGE.md (W4, PF-1) |
| R5 | Test weaker than the description | A "fail-or-value" tolerance (`if let Ok(..) {assert}`, `if !fails(..)`) on behaviour the prompt states; `let _ = fails(..)` no-ops | MEM/olympus-stoolap-decimal.md (TQ r5: a tolerated refused `query_as_serde::<(i64,f64)>` read) |
| R6 | Unfair assert (pins what the prompt does not state and the repo does not establish) | Exact error strings or error-metadata parity between APIs; exact optimization results (offsets, call counts, `> 0` bounds) where the prompt allows a fallback or limits the guarantee to one kind ("For a plain `RegexLexer`"); exact semantic-action literals where the prompt states only an equivalence ("act exactly like it was the only one"); a free-form output reader that rejects a layout the prompt allows; byte-exact generated output; sign of zero; an unstated rounding mode; behaviour inherited from a base bug. **The test for R6 is always: name a correct implementation of the task (every clause satisfied) that the assert rejects.** No such implementation = not R6 (at most Clutter, 1.4) | RAW/kh7fjpada...verifyFairness.json (3 tests, `brittle_message_matching`); RAW/kh77e9a4...verifyFairness.json (12 tests); MEM/olympus-grmtools-multistart.md (fixed by relations, test-v4); MEM/olympus-hbs-usage.md; MEM/olympus-lalrpop-shared.md; V11/tqsim/JUDGE.md (PF-4, W2) |
| R7 | What makes an assert fair (the defence for R6) | Fair only if Prompt-stated, Repo-discoverable (base file:line at the pinned commit, e.g. hashbrown Entry API, Powerset bounds) or Standard external semantics (ISO SQL definitions, Serde's structured forms). Anything else is "Not fair". A quote only grounds what every reading of it implies: if a rival reading of the same quote (3.4 L5) fails the assert, the quote does not ground it | RAW/kh76ht1bm8gj0t2atn40qhkbwn8fn0gx.verifyFairness.json; RAW/kh7bwvka...json; RAW/kh7er36v...json; RAW/kh752jk4...json (fixture-action literals fair where the prompt fixes the mechanism) vs MEM/olympus-grmtools-multistart.md (same kind Not fair where the prompt states an equivalence) |
| R8 | TQA risk (local only, blocks GO, not counted in the predicted TQ verdict) | An assert that rejects a correct implementation although TQ has passed the same kind of assert before. TQ is lenient here; the rollout graders and Trial QA are not | MEM/olympus-lalrpop-shared.md (2026-11-20: the CLI-vs-attribute byte-size equality passed TQ on v38, then failed Orion by one byte, an unfair fail) |

### 1.4 Non-blocking rubric ("CODE QUALITY (not blocking)")

| Category | What it reports | Evidence | Our policy |
|---|---|---|---|
| Gate | the repo's CI gates fail with the test files added (`cargo fmt --check` diffs, `clippy -D warnings` errors) | RAW/kh7a5rcw...verifyFairness.json | fix in the same batch (cheap; also a SolQ/Trial QA quality signal) |
| Clutter | harness plumbing in test bodies (`ran_to_end`, a `Finished` drop guard), draft-iteration names (cw2y, q6_13_dp), free-form report parsers, hard-coded byte counts, unreadable expected strings | RAW/kh725c0v...json, RAW/kh7a5rcw...json | fix, except plumbing another check needs (RH completion marker) |
| Conventions | `::std::`-qualified macros, 1,000-line test fns, `include!` instead of the repo macro | RAW/kh725c0v...json, RAW/kh7a5rcw...json | keep `::std::` (runner macro shadowing, MEM/olympus-runner-macro-shadowing.md); split fns when cheap |
| Scope | duplicate checks across files | RAW/kh7a5rcw...json | drop the duplicate |
| Legacy advisories | suite-wide timeouts, offline cargo, 64-bit `usize` | RAW/kh71tkeaav5dp1avdj8rjfpby98f6fc1.verifyFairness.json, RAW/kh7bwvka...json, RAW/kh7d4nw2...json | note only |
| Brittle but fair (calibration, do NOT raise as R6) | constants produced by base at the pinned commit (lalrpop 0.23.2 byte counts 73691, 194172, ...), a bound relative to base output that every non-regressing implementation meets (`all * 2 < base_one * 3`), a 450-line reader of free-form report wording that accepts many layouts, a 12,183-character Debug expected string generated on base: all four were "Clutter" in the PASS of kh7a5rcw (0 blocking, 9 non-blocking) | RAW/kh7a5rcw04brmsw3g5kwzyw5258h2ft1.verifyFairness.json | fix when cheap (compare against the same run, raw strings over several lines); never call them UNFAIR unless a correct implementation of the task fails them, then R6 (or R8 if TQ passed the kind) |

The stoolap TQ r1 non-blocking items we keep on purpose: `ran_to_end` (RH guard), `::std::` macros (runner),
table names and long fns (cost of churn) [MEM/olympus-stoolap-decimal.md].

### 1.5 Behaviour of the check

- Stochastic: the same kind of assert was "Not fair" on grmtools ("exact semantic-action values") and fair on
  lalrpop fallible actions ("the semantic values produced by their fixture grammars' actions")
  [MEM/olympus-grmtools-multistart.md] [RAW/kh752jk4...json]. Make every exact value self-evidently derived.
- Never re-run a TQ that passed; a re-run found 2 new blockers for others. One blocker left does not predict a
  pass. Many users loop 10-50 rounds; an open-ended description makes it loop
  [/Users/shivam/olympus-work/discord-digest-2026-11-25/DIGEST.md, section TQ].
- It can demand a test that kills your only solve. Add it anyway [MEM/olympus-fp-catches-protected-pass.md].
- In practice the blockers follow the areas gold changed (PLAYBOOK E-TQ), so the gold-diff lens matters.
- A fix can create the next blocker: lalrpop v32's own reader change broke a format TQ had accepted
  [MEM/olympus-lalrpop-shared.md]. Round 2 of the sim exists for this.
- (3 Dec) A pass does not certify completeness. Stoolap 97fd7102 passed TQ (2 Dec 15:38, 0 blocking), passed
  Trial QA, and was accepted. Later local rounds (SHI-166/167, on the v16 delta) still found Direction B classes
  that 97fd7102 has too: later writes into CTAS targets and NULL-first CTAS inference
  [`/Users/shivam/olympus-work/tasks/stoolap-decimal/v16/tqsim/shi166/REPORT.md`].
  - Such deep-round findings keep the sim at NO-GO, but mark them `low paid-risk` in the report (the verdict line stays PASS|FAIL).
  - Weigh them against the cost of a test edit; the lead decides.
- (3 Dec) A pass also says nothing about solvability through P2P. lalrpop v23 passed TQ, then all 7 Orion runs
  were FAIL_REGRESSION from base compile coupling (row 15; vt-vs-vf R-V14).

---

## 2. Every real failure we hit

| # | Date | Task / draft | Verdict | Exact reason (short quote) | Root cause on our side | Lesson | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | 2026-08-19 | pygments kh77e9a4 | FAIL, 12 unfair | prompt "expressly permits harder cases to full-relex and return zero" | tests pinned nonzero replay offsets for ExtendedRegexLexer / DelegatingLexer | where the prompt allows a fallback, assert only what every allowed behaviour shares | RAW/kh77e9a4...verifyFairness.json |
| 2 | 2026-11-08 | handlebars | FAIL, 1 then 2 unfair | `data_read_by_helper_code_is_not_a_template_lookup`; `built_in_helpers_do_not_use_param_subtrees` | pinned helper-read semantics the prompt left open | every strict assert needs a sentence | MEM/olympus-hbs-usage.md |
| 3 | 2026-11-10 | handlebars kh7fjpada | FAIL, 3 unfair | "exact cross-API error-string and metadata equality" | `*_returns_same_error` parity tests | assert error kind, never text or parity, unless stated | RAW/kh7fjpada...verifyFairness.json |
| 4 | 2026-11-02 | grmtools kh752jp1 | 1 unfair (twice) | "exact semantic-action values" | fixture action output pinned as a literal | derive expected values visibly from the fixture | MEM/olympus-grmtools-multistart.md |
| 5 | 2026-10 (two rounds) | lalrpop-shared | 1 unfair (twice) | report test pinned `X -> .` lines; membership report "format-pinning" | report layout the prompt never fixed | check relations, not layout | MEM/olympus-lalrpop-shared.md |
| 6 | 2026-11-19 | lalrpop-shared v32 | FAIL | (a) our new single-state rule broke an accepted report format; (b) a conflict 3 tokens deep untested | own fix regressed; one-depth fixture | re-verify every earlier pass; vary depth | MEM/olympus-lalrpop-shared.md |
| 7 | 2026-11-20 | lalrpop-shared | FAIL x3, one gap each | 64+ terminals (bitset offset); exactly 64 terminals (EOF bit); no_std alloc paths | boundary family found one member per paid round | enumerate the whole boundary/config family before paying (24 tok a round) | MEM/olympus-lalrpop-shared.md, MEM/olympus-tq-sim-before-paid.md |
| 8 | 2026-11-21 | stoolap | FAIL x2, two gaps each | DECIMAL->INTEGER column write; sealed index; sealed index needs 400+ rows; window RANGE frames | the sim marked window frames LOW and dropped it | never drop a stated gap for plausibility; persistence tests need enough rows | MEM/olympus-tq-sim-before-paid.md |
| 9 | 2026-11-21/22 | stoolap r4 | FAIL | SUM(a*1.5) vs SUM(a*1.50) | literal written scale x aggregate untested | multiply literal rules over every consumer | MEM/olympus-stoolap-decimal.md |
| 10 | 2026-11-22 | stoolap r5 | FAIL | the test "tolerated a refused `query_as_serde::<(i64,f64)>` read" | fail-or-value relaxation on stated behaviour; `let _ = fails(..)` | stated behaviour is asserted strictly | MEM/olympus-stoolap-decimal.md |
| 11 | 2026-11-22 | stoolap r6 | FAIL | CTAS over UNION ALL/CASE of two DECIMAL scales must keep the larger scale | rule tested on plain CTAS only | multiply over expression shapes | MEM/olympus-stoolap-decimal.md |
| 12 | 2026-11-26 | stoolap v11 kh725c0v r1 | FAIL, 1 blocker + 4 non-blocking | "No test checks that COPY refuses a CSV or JSON field that is not a number" | the v11 sim probed it, saw gold, base and both agents error, and filed it under "Checked, no gap": "all three error (base is strict on these paths too)" | **a cell is covered only by an assert**; correct behaviour of any CLI proves nothing | RAW/kh725c0v...verifyFairness.json, V11/tq-r1.json, V11/tqsim/lens-writes.md, V11/tqsim/CONTEXT.md (rule d) |
| 13 | 2026-11-26 16:33 | stoolap v11 kh725c0v r2 (test-v11g) | FAIL, 1 blocker | "No test checks that the stoolap command-line shell prints DECIMAL values with their digits (12.30) instead of its fallback text" | gold changed `src/bin/stoolap.rs` (format_value) and no hidden test ran the binary; no static check looked at binaries | when gold edits a shipped binary, a hidden test runs it (`::std::env!("CARGO_BIN_EXE_<name>")`). Now a script check: the `bin-coverage` line of `toolkit/local-gate.sh` (`local_gate_lib.py bins`); it flags test-v11g and passes lalrpop-shared kh7a5rcw, whose tests run CARGO_BIN_EXE_lalrpop (TQ no blocking) | V11/tq-r2.json; RAW/kh7a5rcw04brmsw3g5kwzyw5258h2ft1.verifyFairness.json |
| 14 | 2026-11-27 .. 12-02 | stoolap v15b..v15y kh725c0v | 12 FAILs, mostly 1 blocker each (v15c and v15i: 6). It passed before on v13 and v14, in between on v15e, v15n (5a493ee0), v15o, v15q and v15v, and finally on v15z (97fd7102) | B: window RANGE offsets, DESC and N-PRECEDING ends; stats over whole values only; f64-keyed result cache; MODIFY over a checkpointed DEFAULT; CEILING vs CEIL; FK DECIMAL child vs FLOAT parent and cascade rounding; DECIMAL vs FLOAT with extra digits. A: stats "are not math functions" (v15k); AVG last-digit rounding (v15y) | broad promises ("existing query usage", "math functions") were read as every function; v15w's removal of a row reopened a closed gap; the AVG fix pinned an open convention | narrow the text to what is tested; re-run the static gate after removals too; a pass can still leave classes open (1.5) | `/Users/shivam/olympus-work/tasks/stoolap-decimal/v15/tq-history.md`, `v15/tq-v15{i,k}.txt`, `v15/tq-v15{m,s,u,w,y}.json`, `OLYMPUS_CODEX_MEMORY.md` 27 Nov-2 Dec |
| 15 | 2026-11-29 | lalrpop-shared v23 kh7a5rcw | TQ PASS (0 blocking, 7 non-blocking), every other check PASS | then Orion went 0/7 FAIL_REGRESSION: base 0/348 did not compile against changed internal helpers | the base scope (`--lib`) runs in-crate tests that the rollout grader now resets to base | a TQ PASS says nothing about P2P compile coupling; that is vt-vs-vf R-V14, never a TQ finding | `/Users/shivam/Paperclip/olympus/reviews/lalrpop-shared-v2/evidence/v23/hosted-verifyFairness-final.json`; `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/runs-nov29/` |
| 16 | 2026-12-04 | lalrpop-shared v26m kh7a5rcw | FAIL, 1 blocker + 4 non-blocking | "No test checks that `emit_report(true)` (or `lalrpop --report`) still writes a report of the generated states once the public nonterminals of a grammar share one parser" | the rewritten build path (build/mod.rs) has outputs besides the parser: the .report file, conflict diagnostics printed by report_error, CLI flags. No hidden test opened them, and local TQ never listed them | list EVERY output of every rewritten entry point (files written, messages printed, CLI flags, Configuration options), and give each a matrix cell. v26n: report test in both modes (F2P via #[separate_parsers]) + conflict test (report "Failure" + `lalrpop --report` names the ambiguous nonterminal); 4 mutants killed | /Users/shivam/Paperclip/olympus/pipeline-out/shipd-verifyFairness-1204-1312.json |

Passes after a sim: stoolap TQ r7 PASS on test-v10 after sims r6/r7; lalrpop-shared v38 TQ PASS "after local
audits" [MEM/olympus-stoolap-decimal.md] [MEM/olympus-lalrpop-shared.md]. A thorough sim works; a sim that
drops things does not.

What to copy from the v11 sim and what to change [V11/tqsim/CONTEXT.md] [V11/tqsim/JUDGE.md]:
- Keep: the clause map with ids, lenses per clause family, CLI probes on gold, base and real past patches,
  replaying the host fn's SQL before a probe, two skeptics, a judge who re-runs every repro, `::std::` macros,
  `rustfmt --check` of the patched file, gold defects listed with repro and file:line.
- Change: rule (d) ("a real agent could plausibly write the wrong version") becomes priority only, never a drop
  condition; "Checked, no gap" becomes impossible (each such probe is a matrix cell that needs an assert line);
  the judge's patch must be compiled and run (VT/VF and mutants) before GO, not only parsed.

### 2.1 Backtest of version 1 of this simulator (2026-11-26)

Each real failure of section 2 was walked through the v1 procedure on that draft's real inputs (description,
test patch and solution patch from `RAW/<draft>.view.json`, or the task bundle for older rounds). `tq_prep.py` v1
and v2 were run on the inputs; nothing was built. "v1?" = would v1, followed as written, have flagged it as
blocking before the paid run.

| # | Failure | v1? | Why / where v1 stood | v2 change that catches it |
|---|---|---|---|---|
| 1 | pygments 12 unfair (fallback to zero allowed; guarantee only "for a plain `RegexLexer`") | no | `scan-pins.tsv` v1 had 7 rows and none of the 12 asserts (`assert replay == 14`, `assert replay > 0`, `constructions == 1` are Python numeric compares); no step extracted the latitude ("may instead fall back ... return zero") or the qualifier; L5 "every exact expected value" missed the `> 0` bounds | `latitude.tsv` (S5 L5-qualifier "For a plain", S7 L2-fallback "fall back", L5-qualifier "Harder cases"); pins P11/P12 now hit all 12 fns (2-4 rows each); lens L5b; must-pass alternative (`tq_verify.sh --allowed fallback=...`: return 0 for every non-plain lexer) |
| 2 | hbs 11-08: `data_read_by_helper_code_is_not_a_template_lookup`, then `built_in_helpers_do_not_use_param_subtrees` (+ sibling) | no | no pin pattern applies (exact usage lists everywhere); nothing forced a per-test fairness label or a rival reading of "accessed in the template" / "your own helper" | per-test `tests-fairness.json` checked by `tq_report.py` (every fn needs class, grounding and a rival reading); L5 rival readings (helper code reads counted as reads; built-ins use the whole value); `--allowed` for the rival implementation; `--agent` fails must be grounded |
| 3 | hbs 11-10: 3 `*_returns_same_error` (cross-API error-string and metadata parity) | yes | P1 `to_string()` and P3 `{:?}` hit in helper `assert_same_error`; R6 names the parity case | `helpers.tsv` / `reached_by` column now names exactly the 3 flagged tests, so the finding names the right fns |
| 4 | grmtools: `several_starts_7c1_parse_from_each_start_rule` "exact semantic-action values" (twice) | no | R6 named it, but Appendix B v1 told the judge to keep fixture-derived literals "with a comment", which is what was flagged twice; the pass came from relations (`parse == parse_Stmts`, `twice == 2 * once`) in test-v4 | `latitude.tsv` L7-equivalence rows; Appendix B: where the prompt states an equivalence, assert the relation, never the literal |
| 5 | lalrpop-shared: report test pinned `X -> .` lines; membership reader "format-pinning" | partly | R6 named report formats, but no scan row: the test read `report.lines().any(..)` and `words.starts_with(&[nonterminal, "->", "."])` (tree-gold7 `shared_generated_code_4b1.rs:435-437`), which P2 `.contains("` does not match | P13 layout reader (`.lines()`, `split_whitespace()`, `starts_with(&[`, regexes) now hits lines 435-437; rival-output corpus (L9) shows whether a reader is tolerant |
| 6a | lalrpop v32: our own reader change rejected a layout TQ had accepted | no | round 2 re-read changed fns but had no corpus of allowed layouts to run the new reader on | L9: every layout that passed TQ before and every layout a real agent printed lives in `<V>/tqsim/rivals/` and is an `--allowed` alternative on every reader change |
| 6b | lalrpop v32: conflict 3 tokens deep untested | no | the axis catalogue had sizes/counts but no depth axis; no catalogue entry "handles one step only" | depth / distance / nesting axis (1, 2, 3+), Appendix A entry, gold-scan G7, changed-line coverage of the deep-split code |
| 7 | lalrpop 11-20: 64+ terminals, exactly 64, no_std alloc paths (3 paid rounds) | yes | axis catalogue names 63/64/65 and std/no_std/alloc; the critic closes the family | made mechanical: `gold-scan.tsv` shows `bit / 64`, `bit % 64` (H62) and `alloc::vec::Vec` (H20, H71) in gold; NOREC/NOFILE lines in `tq_cover.sh` output flag cfg-off code |
| 8a | stoolap 11-21: DECIMAL->INTEGER column write | no | the implied-obligation rule only covered CAST into DECIMAL; nothing said a conversion sentence also binds assignment into a column of that type | 3.2 rule (c): every conversion sentence is a matrix over explicit CAST and every implicit conversion path |
| 8b | stoolap 11-21: sealed index, then "needs 400+ rows" | partly | storage/index axis existed; the "400+" figure was hindsight, with no recipe to find a threshold | `base-thresholds.tsv` (SEAL_ROW_THRESHOLD, DEFAULT_SEGMENT_SIZE, ... in the files gold touches); `tq_cover.sh` shows the on-disk branch as ZERO when the fixture is too small |
| 8c | stoolap 11-21: window RANGE frames over DECIMAL | yes, in theory | L3 must map every gold hunk; gold has window.rs H252-H260 (`range_distance`, `PartitionFrames`), but 454 src hunks by reading is where v1's sim dropped it | `tq_cover.sh`: one instrumented gold run lists DEAD/PARTIAL hunks; every one on a D-id is a finding |
| 9 | stoolap r4: `SUM(a*1.5)` vs `SUM(a*1.50)` | no | the shape axis had CASE/COALESCE/UNION ALL/CTAS but no aggregate or other consumer, and no "same value, other written scale" input class | consumer axis (aggregate args, window args, keys, function args, sinks) and input class "same value written differently" |
| 10 | stoolap r5: tolerated refused `query_as_serde::<(i64,f64)>` read | yes | T1 `if let Ok(` matches the real site (`if let Ok(rows) = db.query_as_serde::<(i64, f64), _>(`, `stoolap-decimal/hidden/decimal_type_k4q.rs.v10pre:4122`, and its sibling at 4106) + L4 verdict per row | unchanged; scan rows now carry the enclosing fn |
| 11 | stoolap r6: CTAS over UNION ALL/CASE of two scales | partly | S15 names CTAS and the catalogue lists UNION ALL and CASE, but as separate rows of one shape axis; the blocker was the nesting (CTAS whose source is a UNION ALL / CASE of two scales), which no v1 axis produced | matrix "type-inference site x materialization sink" produces exactly those cells |
| 12 | stoolap v11 r1: COPY CSV/JSON with abc/NaN/inf | yes | M1 is exactly this matrix; "Checked, no gap" is rejected | `lists.tsv` makes S4 inherit S3's path list mechanically; `tq_matrix.py check --hidden` rejects a COVERED cell whose cited line does not mention COPY and the input (it rejects the v11 failure mode: an INSERT 'abc' line cited for COPY; it also flags stale line numbers after an edit) |

Score: v1 would have caught 4 of 15 failure items (3, 7, 10, 12), 8c in theory, and 5, 8b and 11 only partly
(counting 6a/6b and 8a/8b/8c apart). Every miss came from a step that had no mechanical input (no scan row, no matrix axis, no
per-test label) and relied on a lens's diligence.

False-alarm check on PASS verdicts (same walk):
- kh7a5rcw v38 (current era, PASS, 0 blocking, 9 non-blocking): v1 R6 listed "byte-exact generated output" and
  "report formats" as blocking, so v1 would have raised the base byte counts, the base-relative bound and the
  tolerant reader that the platform called Clutter. v2 R6 needs a rejected correct implementation, and 1.4 has
  the calibration row. Its fmt/clippy items are Gate, non-blocking; our `rustfmt_check` gate is a local policy
  gate and never changes the predicted TQ verdict.
- kh752jk4 (legacy PASS): the fixture-action literals the platform called fair stay fair under v2 (the prompt
  fixes the recovery mechanism; the actions are in the test file). Its 3 `untested` requirements would block
  today (17/11 rule), so flagging them is right, not a false alarm.
- kh71dz50 (accepted): its 35 pin rows are structured error kinds (`UnknownField` with path, origin, expected
  fields), all prompt-stated; P1 rows on `.to_string()` of paths are noise the L5 lens closes in one line each.
- kh7a5rcw v38's byte-size equality between the CLI and the attribute passed TQ but failed Orion unfairly: v2
  reports it as R8 TQA_RISK (blocks GO, predicted TQ still PASS), so the prediction stays honest.

### 2.2 Round 2 changes (2026-11-26): deterministic checks, new rows, backtest

Why: round 1 caught 5 of 15 rows, and most fixes were prose for a lens. Round 2 turns the main classes into
scripts. Every new rule below cites its evidence. Nothing was built and nothing was paid; all runs read real
uploaded patches (stoolap `bundle/test-v1..v10.patch`, `v11/test-v11..v11g.patch`, the grmtools
`grm-scout/bundle`, and the `testPatch` of every `RAW/<draft>.view.json`).

New scripts (all in `KIT/`, stdlib only, read-only):

| Script | What it does | Exit |
|---|---|---|
| `tq_static.sh --desc D --test-patch P` | runs every static TQ check below on the exact upload, one line each; the last lines split "predicted paid failure" (size, macros, files, MISSING cells, latpins) from "process item" (open SIBLING / MASKED cells, no vocabulary yet) | 0 ok, 1 blocking |
| `tq_gen.py` (also `tq_matrix.py gen`) | builds the matrices from the description and finds the assert for each cell in the hidden tests | 0, 1 MISSING, 3 no vocab |
| `tq_latpins.py` | QUALIFIER_PIN and EQUIV_LITERAL rows (asserts that pin what the prompt leaves free) | 0, 1 rows |
| `tq_vocab_sql.json` | SQL vocabulary: paths, input classes, families, consumers, conversions, inference sites | |
| `tq_vocab_example_api.json` | example vocabulary for an API task (`"mode": "code"`), made from bytes kh73r58c | |
| `tq_diskcheck.sh` | disk preflight for `tq_verify.sh` / `tq_cover.sh`; names the biggest `target/` dirs | 0, 4 short |

How `tq_gen.py` decides (read its header for detail):
- A sentence that names paths and input classes is a matrix. A sentence with a generic subject ("inputs",
  "these") inherits every path family named before it. Evidence: v11 S4 "Non-numeric, NaN and Inf inputs should
  error." <- S3 "Inserts, updates, copy and parameters"; the paid blocker was COPY x 'abc'
  [RAW/kh725c0v...verifyFairness.json].
- "behave identically to an INSERT" copies every INSERT cell to CAST (v11 S11).
- "Converting to INTEGER drops the fractional part" is a matrix over CAST and every write of a DECIMAL value
  into an INTEGER column (INSERT VALUES, INSERT SELECT, UPDATE, upsert). COPY and parameters are not rows: their
  value is text or f64, not a DECIMAL [MEM/olympus-tq-sim-before-paid.md, 11-21 r1; test-v3 closed it].
- A literal-scale sentence ("kept exact at its written scale") crosses every aggregate the description names;
  the cell needs one statement with the same literal at two scales (`SUM(a*1.5)`, `SUM(a*1.50)`)
  [MEM/olympus-stoolap-decimal.md TQ r4].
- "the larger of the 2 scales" crosses UNION ALL / CASE / COALESCE with CTAS, the sink that stores a type
  (TQ r6). A view or INSERT ... SELECT stores no new type, so they are not rows.
- A cell is COVERED only by an assert whose own statement runs the path, with the input in that statement, in
  file content or loop data, or in a table that statement reads. An error class needs an error assert.
- Status per cell: MISSING = no row of its family and no column of its column family is covered (this predicts
  a paid FAIL). SIBLING = the family is covered elsewhere (NO-GO, close it in the same batch, but it does not
  predict a FAIL alone). MASKED = the only asserts carry two bad classes at once. Evidence for families: on
  test-v11b the platform said non-numbers were covered "through INSERT VALUES, CAST, upsert SET and NaN/inf
  FLOAT values or parameters" and blocked only COPY, although UPDATE x 'abc' had no assert.
- Paths the description never names (DEFAULT, ALTER MODIFY for stoolap v11) are not rows. Decision rule (the
  DEFAULT 'abc' case, gold stores NULL [V11/tqaudit/MATRIX.md; MEM/olympus-stoolap-decimal.md]): leave a cell
  untested ONLY when the prompt does not name its path; never pin gold's breaking value there (PINNED_UNNAMED,
  blocks GO). On a NAMED path, gold breaking the rule is GOLD_NONCOMPLIANT and blocks until gold is fixed or the
  sentence is scoped out. Risk kept: the platform may still raise DEFAULT; that is the lead's call.
- For a non-SQL task the SQL vocabulary does not apply (exit 3). Copy a vocabulary and edit it (paths, classes,
  families; `"mode": "code"` for an API). A family is what the prompt names as ONE thing.

How `tq_latpins.py` decides:
- QUALIFIER_PIN: "For a plain `X`" limits a guarantee; a test fn whose class has another base (ExtendedRegexLexer,
  DelegatingLexer) and pins a number that a zero fallback breaks, or a call count, is UNFAIR [RAW/kh77e9a4...json].
- EQUIV_LITERAL: the prompt names a family with a placeholder (`parse_<name of rule>`) and states an equivalence;
  a fn that runs two members on one input and compares with a literal must assert the relation. Blocking only
  when the fn name shares 3+ content words with the equivalence sentence; else EQUIV_LITERAL_WEAK (advisory,
  grmtools test-v9 / test-v12 passed with that form) [MEM/olympus-grmtools-multistart.md].

Other fixes: `tq_junit.py macros` (used by `tq_verify.sh --std-macros`) missed `include!`; it now has the same
list as `toolkit/lint-std-macros.sh` (F2). `tq_verify.sh` and `tq_cover.sh` call `tq_diskcheck.sh` (F6).

Backtest (before = round 1 result from the journal `backtest:tq` line; after = this round; "caught" = the
script output flags it before the paid run, with no false alarm on the known passes):

| # | Row | Before | After | How checked |
|---|---|---|---|---|
| 1 | pygments 12 unfair | no | yes | `tq_latpins.py` on kh77e9a4: 15 QUALIFIER_PIN rows in exactly the 12 RAW fns, none extra |
| 2 | hbs 11-08 helper-read semantics | no | no | judgement only (fairness table, rival reading). A negated-name list hit 19 of 84 fns: too noisy, not added |
| 3 | hbs 11-10 `*_returns_same_error` | yes | yes | `tq_prep.py` re-run: `assert_same_error` reaches exactly the 3 RAW fns |
| 4 | grmtools literal action values | no | yes | EQUIV_LITERAL 4 rows on test-v2 and test-v3; 0 on test-v4 and test-v7 (PASS); only WEAK on test-v9/v12/v15 (PASS) |
| 5 | lalrpop `X -> .` report reader | partly | partly | P13 matches tree-gold7 `shared_generated_code_4b1.rs:435-437`; the verdict needs L5/L9 |
| 6a | lalrpop v32 reader regression | no | partly | `tq_static.sh` re-runs every static check on each edit; the rival `--allowed` runs still need a build |
| 6b | conflict 3 tokens deep | no | no | no static signal |
| 7 | lalrpop 64 / exactly 64 / no_std | yes | yes | `tq_prep.py` re-run: gold-scan H62 G1 (`parse_table.rs:659-715`), H20 G4 |
| 8a | DECIMAL -> INTEGER column write | no | yes | CONV_INT insert and update families MISSING on test-v2 (r1), covered on test-v3 |
| 8b | sealed index, 400+ rows | partly | partly | a fixture-vs-constant script did not single out the 300 -> 400 change and left 8 constants open on test-v10 (PASS); removed. Needs `tq_cover.sh` |
| 8c | window RANGE frames | in theory | in theory | needs the `tq_cover.sh` build (not run: no builds this round) |
| 9 | `SUM(a*1.5)` vs `SUM(a*1.50)` | no | yes | aggregate family MISSING on test-v2..v7 (r4 was test-v7), covered on test-v8 |
| 10 | tolerated refused read | yes | yes | TOLERANT T1 matches `.v10pre:4106` and `:4122` |
| 11 | CTAS over UNION ALL / CASE | partly | yes | CTAS family MISSING on test-v8 and test-v9 (r6), covered on test-v10 |
| 12 = F3 | COPY x 'abc' / NaN / inf | yes (by a lens) | yes (by a script) | MISSING = exactly COPY CSV/JSON x non-numbers on test-v11 and test-v11b; 0 MISSING on test-v11c..v11g |
| F-DEF | gold breaks the rule on an unnamed path (DEFAULT 'abc') | no rule | yes | DEFAULT is not a row on v11g and nothing pins it; a synthetic NULL assert is PINNED_UNNAMED |
| F1 | 314 KB test file (prechecks) | not a TQ step | yes | `tq_static.sh` size FAIL on test-v11e (314355), ok on v11d (262384), v11f, v11g |
| F2 | bare `include!` after the split (VS) | missed | yes | macros scan flags v11f line 4046; clean on v11g, v11b, test-v10 |
| F6 | disk full, no names | no | yes | `tq_diskcheck.sh` lists the biggest `target/` dirs and marks the current task |

Score: the 15 round-1 rows went from 5 caught (with 8c "in theory" counted, as round 1 did) to 10. The 5 new rows
are caught. F4 (RH), F5 (SolQ) and F7 (no local solver runs) are not TQ rows; nothing in this folder runs a
solver (grep for codex / run_orion_sim / run_vega_sim finds nothing).

False alarms on known passes (must stay silent): stoolap test-v10 (r7 PASS): 0 MISSING (5 SIBLING NO-GO items),
0 latpins. grmtools test-v4 and test-v7: 0 rows. All 12 PASS drafts in `RAW/` (latest test patch): no MISSING,
no blocking latpins row. ndarray kh7d4nw2 got 2 false MISSING from the SQL vocabulary; `applies_if` fixed it.

Every MISSING the generator reports on the 16 stoolap test versions matches a real paid blocker of the same or
a later round. On the current tests (test-v11g) it reports 0 MISSING and 7 SIBLING cells: text parameters with
'abc' / 'NaN' / 'inf', MIN/MAX and AVG with two literal scales, CTAS over COALESCE, and upsert into an INTEGER
column. They do not predict a FAIL, but they keep the sim at NO-GO until each has an assert or a reason.

---

## 3. Local simulation procedure

### 3.0 Inputs and task layout

Everything is read-only except `<V>/tqsim/r<k>/`, `<V>/tqsim/verify-*` (written by `tq_verify.sh`) and
`<V>/scratch/`.

| Input | Where (generic) | stoolap v11 example |
|---|---|---|
| base clone at the base commit | `<T>/repo/` | `.../stoolap-decimal/repo` @ 07b17f45 |
| gold worktree | `<T>/gold/` (git worktree) | `.../stoolap-decimal/gold` |
| description (exact upload) | `<V>/description-v<N>.txt` | V11/description-v11.txt |
| test patch (exact upload, holds test.sh + hidden files) | `<V>/test-v<N>[x].patch` | V11/test-v11d.patch |
| hidden test file(s) | inside the test patch; working copy `<V>/tests/` | V11/tests/decimal_type_k4q.rs |
| solution patch (exact upload) | `<V>/solution-v<N>[x].patch` | V11/solution-v11c.patch |
| Dockerfile | `<V>/Dockerfile-v<N>` | V11/current-Dockerfile |
| prebuilt CLIs (repos with a CLI) | `<V>/bin/` (base, gold built from the CURRENT solution sha, past agents) | V11/bin/stoolap-gold-v11b, stoolap-orion-v10patch, stoolap-vega-v10patch; `<T>/bin/stoolap-base` |
| real past agent patches | `<T>/wt-*` worktrees, `<T>/runs/<batch>/<run>/solution-patch.patch` (+ eval-result.json, junit) | `<T>/wt-orion`, `<T>/wt-vega`, `<T>/runs/probe-v10/*/` |
| soft-assert harness (every failing assert, not the first) | `<V>/soft/` | V11/soft/make_soft.py, run-soft.sh |
| earlier paid TQ reports | `<V>/tq-r*.json`, older `<T>/v*/tq-r*.json` | V11/tq-r1.json |
| earlier sims | `<V>/tqsim/` (JUDGE.md, lens-*.md) | V11/tqsim/, V11/tqaudit/ |
| (v2) rival layouts, allowed alternatives | `<V>/tqsim/rivals/` (one output file per allowed layout, kept across rounds), `<V>/tqsim/r<k>/allowed/<name>.patch` (diff of a scratch copy of gold) | lalrpop-shared: gold's report, Orion's `State N: shared by A, B` + `Core K` group lines, the v31 layout TQ accepted |
| (v2) changed-line coverage | `<V>/tqsim/cover-r<k>.tsv` and `.md` from `tq_cover.sh` (3.8a) | none yet (first run is the next stoolap round) |
| STATE and D-MAP | the task's Paperclip issue documents | |

Never point `CARGO_TARGET_DIR` at `gold/target`: building base tests there overwrote the gold CLI once
[MEM/olympus-stoolap-decimal.md]. Use the copies in `<V>/bin/` and check they match the current solution sha.

### 3.1 Step 1: mechanical inputs (2 min)

```
python3 -I /Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_prep.py \
  --task <T> --version v<N> --round <k>
```
Writes `<V>/tqsim/r<k>/inputs/`: `description.txt`, `sentences.tsv`, `requirements.skeleton.json`, `hidden/`
(exact uploaded test files), `tests-index.tsv`, `scan-tolerant.tsv`, `scan-pins.tsv`, `scan-clutter.tsv`,
`gold-diff.tsv`, `gold-files.tsv`, `ci-gates.tsv`, `prior-blockers.tsv`, `MANIFEST.json`, `README.md`, and since
v2:
- `latitude.tsv`: every may / fall back / instead / at most / no later than / "for a plain X" / "harder cases" /
  e.g. / "same as" / "continue to" marker per sentence (lens L5b);
- `lists.tsv`: every sentence that lists paths or kinds (a matrix row axis) and every later sentence with a
  generic subject ("inputs", "these", "values") that INHERITS that list (stoolap v11: `S4 INHERITS S3`, so
  "Non-numeric, NaN and Inf inputs should error" is multiplied over "Inserts, updates, copy and parameters");
- `helpers.tsv` and the `enclosing_fn`, `fn_kind`, `tests_reaching`, `reached_by` columns of both scan files: a
  pin in a helper is a pin in every test that reaches it (hbs: `assert_same_error` -> the 3 flagged tests);
- pins P11 numeric compares (`assert x == 14`, `assert x > 0`, `assert_eq!(n, 3)`), P12 call / event counts,
  P13 free-form output readers (`.lines()`, `split_whitespace()`, `starts_with(&[..])`, regexes on output);
- `tests-fairness.skeleton.json`: one row per test fn for L5;
- `gold-scan.tsv`: every gold `+` line with width arithmetic (G1 `bit / 64`), thresholds (G2), capacities (G3),
  cfg / feature / `alloc::` / env (G4), type limits and casts (G5), error branches (G6), depth loops (G7);
- `base-thresholds.tsv`: base consts named seal / flush / segment / chunk / batch / limit / max ... in the files
  gold modifies.
Pass `--desc/--test-patch/--solution-patch` when the newest file by mtime is not the uploaded one. The lenses read
`inputs/hidden/`, never the working copy, so they judge exactly what the platform sees. On stoolap v11 (test-v11b,
solution-v11c) it finds 16 sentences, 5 latitude rows, 10 list rows, 24 fns, 693 assert sites, 13 tolerant sites,
79 pin sites, 15 helpers, 454 src hunks, 427 gold-scan rows, 83 base thresholds, 14 CI gate lines and the 5 rows
of tq-r1.

### 3.2 Step 2: requirements table (the platform's own first step)

Write `<V>/tqsim/r<k>/requirements.json` from the skeleton, in the legacy platform shape:
`{id, requirement, sourceQuote, axes, covered, coveringTests, gapKind, suggestion}`.
- One row per testable promise. A sentence naming N things gives N rows or one matrix ("Inserts, updates, copy
  and parameters ... error if ...").
- Implied obligations count: "Converting to a DECIMAL(p,s) should behave identically to an INSERT" makes CAST a
  write path; "Answers should be unaffected by storage, index or key(s)" multiplies every rule over storage modes
  and index kinds; "Existing query, function and API usage ... should continue to succeed" imports the base
  behaviour of every existing path the feature touches (sample it with the twin oracle: same input on base with
  the old type).
- `covered` is `yes` only with the fn names AND line numbers of asserts that fail a named wrong implementation.
- (v2) Rules that make the implied obligations mechanical:
  (a) **List inheritance.** Every `INHERITS` row of `lists.tsv` joins the inherited list's matrix: the list's
      items are rows, the inheriting sentence's classes are columns. A generic-subject rule ("inputs should
      error") is never tested on "some" paths; it is tested on every path of the list (v11 r1).
  (b) **Equivalence clauses** (`latitude.tsv` L7: "same as", "identically", "act exactly like", "as before",
      "continue to") are tested differentially: expected = the reference computed in the same test (the other
      entry point, base with the old type, the one-start grammar), never a literal (grmtools: two Not-fair rounds
      on literals, a pass on relations).
  (c) **Conversion sentences** ("Converting to INTEGER drops the fractional part") bind explicit CAST AND every
      implicit conversion into that type: INSERT VALUES / INSERT SELECT / UPDATE SET / upsert / COPY / parameter
      into a column of that type, ALTER/MODIFY COLUMN to that type, CTAS of an expression of that type, and the
      comparison coercion (stoolap 11-21: DECIMAL->INTEGER column write).
  (d) **Latitude clauses** (L1 may, L2 fall back / instead, L3 bounds, L4 unspecified, L5 qualifiers) each
      free an output. Write the freed output and every allowed choice into the requirement row (`axes`); L5b
      checks every assert on that output against every allowed choice.
  (e) **Example lists** (L6 e.g. / like / such as / including) are illustrations: they set the minimum coverage
      (each example is a cell) but the rule they illustrate is the requirement.

### 3.3 Step 3: axes and coverage matrices

Pointer sentences (kit 10 Dec, site-derived): a sentence like "Writes, including DDL, at any level count" or
"wherever X works today" states every behaviour under it. List every statement form, overload, entry point,
mode and storage path it covers, give each its own row, and either test it or show why no fair observation
exists. The paid TQ found exactly this class on stoolap v1r (MODIFY COLUMN, RENAME TO, a repeated read counted
once, a bad DSN value). Prove every new test with a mutant; a test whose observation the harness never reads
back is vacuous (v1s: SHOW TABLES went through execute and always printed "0 rows"). When the surface runs to
hundreds of cells, build the cases from a stock-twin matrix instead of by hand.

For storage-sensitive behavior, trace each pathway from the public operation to the code that handles fresh,
sealed, and reopened data. Test success and rejection at each distinct path that the feature changes. For
numeric schema changes, list source-type changes, scale-only changes, precision-only changes at the same
scale, and changes to both dimensions. Verify values and schema on rejection. For aggregates, include normal
inputs, intermediate overflow that later cancels, and the published behavior when the result remains out of
range. Run the supported observations on the reference and a deliberately faulty alternative.

(Round 3, 27 Nov) Close the storage family in one batch, not one cell per paid round (stoolap needed five TQ
rounds: COPY input, CLI output, MODIFY on sealed rows, precision-only MODIFY, per-volume SUM overflow):
1. Parity test: one hidden test runs the same statements on a memory database and on a file database and compares
   every answer after a checkpoint, after reopening and after a second checkpoint, with and without
   checkpoint-on-close. Scenarios: three or more volumes (two sealed, one recent), sealed rows deleted and updated,
   values beyond f64 precision, 38-digit values whose running sum overflows between volumes, indexes, and every
   DDL type change (scale wider, narrower, precision only, from FLOAT/TEXT/INTEGER, to INTEGER/FLOAT/TEXT).
   Value sources: a value stored in the row, and a value a sealed row reads from the schema default because the
   column was added after the checkpoint (stoolap SolQ r4: MODIFY of such a column turned DEFAULT 'abc' into NULL).
   Consumers: SUM/AVG/MIN/MAX/COUNT/COUNT DISTINCT, GROUP BY, ORDER BY, DISTINCT, =, ranges, IN, BETWEEN, joins,
   full row lists. Anchor a few exact memory answers so the base fails. Allow an error only where the
   description leaves overflow open, and then require the exact value when one is given. Worked example:
   `stoolap-decimal/v12/merge/out/tests/decimal_k4q_parts/storage_and_queries.rs`,
   `checkpointed_answers_match_memory_answers`.
2. Storage mutants: list the gold's storage-path decisions (per-volume sums and min/max, zone-map bounds, bloom
   probes, rescale on retype, retype validation, index key encoding). Write one plausible wrong change per decision,
   run the hidden tests against each in the gold tree, restore with git, and require each live-path mutant to fail a
   named test. Grep callers first: a mutant in code with no production caller is not a gap. Worked example and
   runner: `stoolap-decimal/v12/sweep/mutants.py` (results in `v12/sweep/mut-out/mutants.json`).

Archive each complete Shipd Test Quality result under `<V>/tq-review/`. The upload gate checks
`<V>/tq-finding-replays.json` against the four artifact hashes. `finding_replays.py list --report <file>` prints
finding IDs. Use `record` with the `--report` arguments, the four artifacts, and `--cases` pointing to a JSON map
from finding ID to `test` (JUnit classname followed by `::` and testcase name), `reference`, `faulty`, and
`faulty_patch` paths. The matching assertion must pass on the reference and fail on the faulty variant. The
candidate must be replayed after any of the four artifact hashes change.

(Round 2) Start with the generated matrices: `python3 -I KIT/tq_gen.py --desc <desc> --test-patch <patch>
--out-dir <V>/tqsim/r<k>/gen` (a non-SQL task needs its own `--vocab`, see 2.2). Every MISSING, SIBLING and
MASKED cell of `gen-cells.tsv` is a cell of this step; hand-made matrices add the axes the vocabulary lacks.
For every requirement with more than one entry point, type, config or input class:
```
python3 -I /Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_matrix.py example > <V>/tqsim/r<k>/axes-M1.json      # edit rows/cols/na
python3 -I /Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_matrix.py init --axes <V>/tqsim/r<k>/axes-M1.json --out <V>/tqsim/r<k>/matrix-M1.json
```
Axis catalogue (take every axis the description names or implies):
- entry points: every statement or API path that reaches the rule (INSERT VALUES / INSERT SELECT / UPDATE /
  upsert / COPY CSV / COPY JSON / text, f64 and i64 parameters / DEFAULT / ALTER / CAST; `get_*` and `try_get_*`;
  u32/u64/i32/i64; Buf/BufMut; LALR / lane table / recursive ascent; `parse` and `parse_<rule>`);
- input classes the description states: valid, boundary +-1, ties of both signs, overflow including carry,
  non-numeric text, NaN, +Inf, -Inf, empty, NULL, more digits than an f64 holds, negative, zero;
- shapes and wrappers: CASE, COALESCE, NULLIF, UNION ALL, derived table, CTAS, subquery, IN, BETWEEN; Option,
  Tagged, Either, maps, sequences; partials, helpers, lookups;
- configs: feature flags (std / no_std / alloc), order modes, memory and file storage, hot / checkpointed /
  reopened / WAL replay with enough rows to reach on-disk structures (400+ for stoolap's sealed index);
- sizes and counts: 0, 1, 2, 3+ of a repeated thing; representation thresholds (63/64/65, 2^k +- 1, 38 digits).
- (v2) consumers of a value: aggregate arguments (SUM/AVG/MIN/MAX/COUNT DISTINCT over an expression), window
  function arguments and frame offsets, GROUP BY / ORDER BY / DISTINCT keys, JOIN and index keys, function
  arguments, projections, WHERE / HAVING, and materialization sinks (CTAS, INSERT SELECT into a new table, views,
  SHOW CREATE). A literal or type rule crosses every consumer (stoolap r4: `SUM(a*1.5)` vs `SUM(a*1.50)`);
- (v2) type-inference sites x materialization sinks: every place a result type is inferred from two or more
  inputs (UNION ALL, CASE branches, COALESCE, NULLIF, GREATEST/LEAST, IN and VALUES lists) crossed with every
  sink that stores the inferred type (stoolap r6: CTAS over UNION ALL/CASE of two scales);
- (v2) input class "the same value written differently": 1.5 vs 1.50, 10 vs 1e1, '1.50' text vs 1.50 literal,
  -0 vs 0, leading/trailing zeros, case of keys (stoolap r4; Figment case-insensitive);
- (v2) depth / distance / nesting: 1, 2 and 3+ levels of lookahead, nesting, recursion, chain length, conflict
  depth (lalrpop v32: a conflict 3 tokens deep);
- (v2) thresholds read, not guessed: every G1/G2/G3/G5 row of `gold-scan.tsv` is a boundary axis with N-1, N,
  N+1 (63/64/65 terminals from `bit / 64`); every G4 row is a config axis (std / no_std / alloc, each feature);
  every `base-thresholds.tsv` const on a stated path (flush, seal, segment, chunk, compression) sets the fixture
  size above it, and the coverage run (3.8) must show the on-disk branch executed.

Each cell ends as COVERED (file:line + the wrong implementation it kills), MISSING (probe, gold output, base
output, proposed assert), GOLD_NONCOMPLIANT or NOT_APPLICABLE (a reason why the cell cannot exist).
"Agents get it right", "base already does it" and "low plausibility" are rejected by `tq_matrix.py check`.
(v2) Give every row and column a `grep` regex (row P5 COPY CSV: `(?i)COPY .*FORMAT CSV`; col C1: `abc`) and run
`tq_matrix.py check --hidden <V>/tqsim/r<k>/inputs/hidden <matrices>` (after step 8: `--hidden` = the candidate
tree's test dir). A COVERED cell whose cited line has no match for both regexes within 30 lines above (5 below)
is INVALID; a COVERED cell without regexes is printed UNVERIFIED. On the v11 inputs this rejects the INSERT 'abc'
line cited for the COPY rows and accepts the v11d COPY loop at 3955-3975.

### 3.4 Step 4: lens round 1 (parallel, read-only)

Write `<V>/tqsim/r<k>/CONTEXT.md` first (template in AGENTS.md): the check's blocking rules (section 1.3), the
read-only file list from 3.0, the clause ids, the CLIs and their usage, and the hard rules. Then run these lenses
as parallel read-only subagents. Each writes `lens-<name>.md` and `findings-<name>.json` (finding schema in 5.2)
and keeps scratch probes under `<V>/tqsim/r<k>/scratch/<name>/`. No cargo, no network; behaviour claims only
from CLI runs on BOTH gold and base (and past-agent CLIs where they exist), with the exact input and outputs.
For a repo without a CLI, a lens writes the probe as a small test file and hands it to the judge, who runs it
with `tq_verify.sh --probe` (step 8).

| Lens | Covers | Must output |
|---|---|---|
| L1 coverage, one per clause family (4 D-ids or fewer each) | R1, R3, R4 | for each D-id at least 2 plausible wrong implementations (catalogue in Appendix A), the grep that shows whether an assert kills each, the probe and gold/base output for each survivor; (v2) for each D-id the boundary, config and depth rows of `gold-scan.tsv` and `base-thresholds.tsv` on its code path, each as a cell |
| L2 matrix | R2 | every cell of every matrix filled; the probes for MISSING cells; host fn and anchor line for each proposed assert |
| L3 gold-diff | R1, R4 | (v2) start from `<V>/tqsim/cover-r<k>.tsv` (step 3.8a, one instrumented gold run): every DEAD or PARTIAL hunk mapped to a D-id or to "no stated behaviour" (perf, refactor, logging, with the reason); a DEAD/PARTIAL hunk on a D-id is a COVERAGE_GAP or MATRIX_GAP finding citing its ZERO lines (an error branch never reached = a missing matrix cell); NOFILE/NOEXEC hunks with G4 rows are config cells. Then every LIVE hunk on a D-id whose wrong value could still pass: a revert mutant with `/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_mutants.py revert` (one per hunk cluster of the same fn). Without a coverage run (no llvm-tools), fall back to v1: map every hunk by reading, and say so in JUDGE.md |
| L4 weak tests | R5, R4 | a verdict for every row of `scan-tolerant.tsv` (a row in a helper is judged for every fn in its `reached_by`); every assert weaker than its own comment or fn name; every `let _ =` no-op |
| L5 fairness | R6, R7, R8 | (v2) the platform's own table: fill `<V>/tqsim/r<k>/tests-fairness.json` from `inputs/tests-fairness.skeleton.json`, one row per test fn: `verifies` (D-ids), `fairness` (Prompt-stated with the quote / Repo-discoverable with base file:line / Standard external semantics named / Not fair), `grounding`, `rival` and `rival_passes`, `concerns`. The **rival reading** is the most different implementation the grounding quote still allows (helper code reads counted as reads; built-in helpers using the whole value; a full re-lex returning 0 for an ExtendedRegexLexer; another report layout; another error message). If the rival fails the fn, the fn is Not fair (R6) unless the rival breaks another clause (say which). Every row of `scan-pins.tsv` gets a class too, for every fn in its `reached_by`. Every assert a real past agent fails (`--agent` modes, soft harness) must have a grounded row. Back-compat expectations checked on base with the old type. `tq_report.py` refuses a table with a missing fn |
| L5b latitude | R6 | (v2) for every row of `latitude.tsv`: the output it frees (return value, offset, count, order, error vs value, layout) and its allowed choices; grep every assert on that output (P11/P12/P13 rows help) and decide whether each allowed choice passes it. An assert one allowed choice fails is UNFAIR; for a qualifier ("For a plain `RegexLexer`"), every assert of the qualified guarantee on a subject outside the qualifier (subclass, wrapper, composite) is UNFAIR unless another sentence extends it. Write one `--allowed` patch per latitude clause that frees an output (step 8) |
| L6 regressions | R2 priority | for each D-id x path, base behaviour: where base already enforces the rule, a lenient new path is a regression; mark it priority 1 (the platform cites this) |
| L7 prior | PRIOR_OPEN | every row of `prior-blockers.tsv` and every MUST FIX of earlier sims: the assert line that now closes it, re-run on gold |
| L8 quality (non-blocking) | Gate, Clutter, Conventions, Scope | the CI gates from `ci-gates.tsv` (`rustfmt --check` on the hidden files needs no build; clippy runs in step 8), clutter and convention rows from `scan-clutter.tsv`, each marked FIX NOW or KEEP with the check that needs it; the 1.4 calibration row decides brittle-but-fair items (never UNFAIR) |
| L9 rival outputs (only if a test reads free-form output: reports, rendered text, messages) | R6, R8 | (v2) `<V>/tqsim/rivals/`: one file per layout a correct implementation could print (at least: gold's, every layout any real agent printed, every layout an earlier paid TQ accepted, and two hand-written variants that reorder, re-word and regroup), each turned into an `--allowed` patch of gold's printer; the reader must accept all of them and still reject a wrong-content variant (a mutant). Every reader change re-runs the whole corpus (lalrpop v32) |

### 3.5 Step 5: two skeptics per finding

Two independent subagents per finding, each told to break it:
- REFUTED needs either the line of an existing assert that fails the wrong implementation, or proof that the
  description does not state the behaviour (then it moves to `low_value` with the missing clause named);
- ADJUSTED fixes the probe, the anchor or the proposed assert;
- CONFIRMED re-runs the probe and agrees.
A finding is dropped only when BOTH skeptics refute it. One refutation and one confirmation is PLAUSIBLE and
still blocks (strict).

### 3.6 Step 6: completeness critic and class closure

One critic reads every matrix, `requirements.json` and every surviving finding:
- For each finding, list its class: the same input class on every path, the same path with every input class,
  the same mechanism at every boundary size and config. Every sibling becomes a matrix cell, and every sibling
  that is not COVERED joins the SAME batch. One gap found means its whole kind is fixed now (stoolap: COPY x
  'abc' implies COPY x NaN/Inf/-Inf, JSON x all of them, UPDATE/INSERT SELECT/MODIFY x 'abc').
- Every D-id with no covering test and no finding gets a second look.
- Every row of `prior-blockers.tsv` is closed.
- (v2) Closure lists that must be empty before step 7: every `lists.tsv` LIST/INHERITS pair has a matrix; every
  `latitude.tsv` row has an L5b verdict (and an `--allowed` patch when it frees an output); every
  `tests-fairness.json` row is filled; every DEAD/PARTIAL hunk of `cover-r<k>.tsv` is mapped; every G1/G2/G3/G4/
  G5/G7 row of `gold-scan.tsv` on a stated path is a matrix cell or has a one-line reason (dead code, logging,
  perf); every `base-thresholds.tsv` const on a stated persistence path is crossed by a fixture.

### 3.7 Step 7: judge

The judge re-runs every must-fix repro on gold and base (and past-agent CLIs) and writes
`<V>/tqsim/r<k>/JUDGE.md` plus `<V>/tqsim/r<k>/scratch/judge/final.<ext>` (the whole patched hidden file) and
`judge.patch` (diff against `inputs/hidden/`):
- adds an assert for EVERY blocking finding and every open matrix cell, in the host fn the platform would name,
  in the file's style (`::std::` macros, the completion marker last, fresh descriptive table names, expected
  values copied from gold output), each with an atomicity check where the rule is an error (table unchanged);
- relaxes every Not-fair assert to what every allowed behaviour shares; removes no-ops; (v2) turns literals of
  equivalence-stated behaviour into relations (Appendix B);
- never relaxes a stated rule into fail-or-value;
- (v2) writes `<V>/tqsim/r<k>/allowed/<name>.patch` for every latitude clause that frees an output (L5b), every
  rival reading L5 accepted as correct, and every rival layout (L9): an edit of a scratch copy of gold that makes
  the other allowed choice (return 0 for every non-plain lexer; a different error message in the new API; a
  re-grouped report), `git diff` against gold. Each must PASS every new test in step 8;
- lists GOLD_DEFECT findings (gold breaks a stated clause) with repro and file:line for gold-engineer; they keep
  the verdict NO-GO until gold is fixed and tested, or the sentence is scoped out of the description;
- reports the fn flips of real past rollouts (soft harness), the needle budget against solvability (more asserts
  lower solve rates; the answer is a narrower description, never a dropped gap), and the remaining risk.

### 3.8 Step 8: mechanical verification (the only step that builds)

```
/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_candidate.sh --task <T> --test-patch <V>/test-v<N>x.patch \
  --out <V>/tqsim/r<k>/candidate-test.patch tests/<hidden>.rs=<V>/tqsim/r<k>/scratch/judge/final.rs
/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_verify.sh --task <T> --version v<N> --label r<k> \
  --test-patch <V>/tqsim/r<k>/candidate-test.patch \
  --mutant <name>=<V>/tqsim/r<k>/mutants/<name>.patch ...   # one per new assert family, plus L3 reverts
  --allowed <name>=<V>/tqsim/r<k>/allowed/<name>.patch ...   # (v2) must PASS every new test, else UNFAIR
  --agent <name>=<T>/runs/<batch>/<run>/solution-patch.patch # (v2) real past patches on base, informational
  --reps 3 --marker ran_to_end --std-macros                  # marker / macros only if the task uses them
```
`tq_verify.sh` takes the heavy-job lock, builds with `CARGO_BUILD_JOBS=2 nice -n 10`, offline, in scratch
clones, and checks: every new test passes on gold 3 times with the same names; every P2P test passes on gold and
base; every F2P test fails at base with the same names; every mutant fails at least one new test; `rustfmt
--check` is clean; no bare std macro (the list includes `include!` since round 2); every test fn calls the marker. Results:
`<V>/tqsim/verify-r<k>.md|json` and `verify-r<k>-logs/`. A mutant that does not compile proves nothing.
(v2) Every `allow-<name>-new` mode must pass every new test (a failing test is an UNFAIR finding: the
alternative satisfies every clause); every `agent-<name>-new` failure is listed as info and needs a grounded row
in `tests-fairness.json`. Then re-fill the matrix cells as COVERED with the new line numbers and run
`/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_matrix.py check --hidden <candidate tests dir> <V>/tqsim/r<k>/matrix-M*.json` (exit 0).
Run `--dry-run` first to see the plan.

#### 3.8a Changed-line coverage (v2; run it BEFORE the lenses, right after step 1, and again on the candidate)

```
/Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_cover.sh --task <T> --version v<N> --label r<k>   --test-patch <V>/test-v<N>x.patch --solution-patch <V>/solution-v<N>x.patch   # --dry-run first
```
One gold build with `-C instrument-coverage` (heavy-job lock, `CARGO_BUILD_JOBS=2 nice -n 10`, offline, its own
target dir), only the hidden test targets run (not test.sh, which unsets RUSTFLAGS), then `llvm-profdata` /
`llvm-cov` of the tree's toolchain (stable has them under `~/.rustup/toolchains/stable-*/lib/rustlib/*/bin`).
Output `<V>/tqsim/cover-r<k>.tsv|-lines.tsv|.md`: every added src line HIT / ZERO / NOREC / NOFILE, per hunk
DEAD / PARTIAL / LIVE / NOEXEC / NOFILE, with the same H ids as `gold-diff.tsv`. It is the L3 lens's input and
the mechanical proof of the threshold rows (an on-disk branch that stays ZERO means the fixture is too small).
On the candidate, every ZERO line that L3 mapped to a D-id must be HIT, or carry a written reason. Gate
`changed_lines_reviewed`.

### 3.9 Step 9: round 2 (narrower)

On the candidate file: L1 and L5 only on changed fns and new asserts (a new assert can be unfair, lalrpop v32),
L7 again, the critic again. Anything new goes back to step 7. Stop after round 2; a third round means the
description is too open: report it to the lead [MEM/olympus-tq-sim-before-paid.md] [PLAYBOOK E-TQ, SL-6].

### 3.10 Step 10: report

Merge the judged findings into `<V>/tqsim/r<k>/findings.json` (schema 5.2, template from
`python3 -I /Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_report.py --template`), set the gates from `verify-r<k>.json`, then:
```
python3 -I /Users/shivam/Paperclip/olympus/team/toolkit/verifyFairness/tq_report.py <V>/tqsim/r<k>/findings.json --out <V>/tqsim/r<k> \
  --requirements <V>/tqsim/r<k>/requirements.json --matrix <V>/tqsim/r<k>/matrix-M*.json \
  --tests-fairness <V>/tqsim/r<k>/tests-fairness.json --tests-index <V>/tqsim/r<k>/inputs/tests-index.tsv
```
It writes `TQ-SIM-r<k>.json` and `TQ-SIM-r<k>.md` and prints the GO / NO-GO line (exit 0 = GO). (v2) The line
ends with `predicted TQ: PASS|FAIL`, which counts only the kinds the platform blocks on; TQA_RISK (R8) and the
local gates can make it NO-GO with a predicted PASS. An incomplete `tests-fairness.json` (a fn without a row,
a class without grounding or rival) is exit 2; a missing one is a local PROCESS_OPEN item (NO-GO, prediction
unknown); a "Not fair" row with no UNFAIR finding is a FAIRNESS_OPEN item that counts as a predicted FAIL. Never
a silent pass.

---

## 4. PASS criteria (GO), mirroring the platform's blocking rules

GO only when ALL of these hold; when in doubt the item blocks:

1. Zero blocking findings of any kind in 1.3 whose final state is CONFIRMED, ADJUSTED, PLAUSIBLE or unverified.
   Only a double REFUTED (or a judge REFUTED citing the killing assert line) drops a finding.
2. Every row of `requirements.json` is `covered: yes`, with fn names and assert lines.
3. Every matrix cell is COVERED or NOT_APPLICABLE with a real impossibility reason (`tq_matrix.py check` exit 0).
4. Zero Not-fair asserts; every test fn (tests-fairness.json, checked by `tq_report.py`) and every pin has a
   fairness class with its quote, base file:line or named standard, and a rival reading that passes.
5. Zero fail-or-value tolerances on stated behaviour and zero no-op asserts.
6. Every src hunk of gold is mapped, and every mapped hunk's revert mutant fails some assert (L3 + step 8);
   survivors are only behaviours the prompt leaves ambiguous. (v2) On the candidate, no ZERO line of a hunk
   mapped to a D-id is left without an assert or a written reason (3.8a, gate `changed_lines_reviewed`).
7. Zero GOLD_DEFECT on a stated clause (fix gold and test it, or scope the sentence; both re-stale checks, so
   the lead decides, but the sim never says GO over one).
8. Every earlier paid TQ blocker is closed and re-verified on gold.
9. Step 8 green: gold 3x, base F2P all fail with the same names, P2P pass at both, each mutant killed,
   rustfmt clean, harness rules (marker, `::std::` macros) kept.
10. Round 2 done with nothing new.
11. (v2) Every `--allowed` alternative (one per latitude clause that frees an output, each accepted rival
    reading, each rival layout) passes every new test (gate `allowed_alternatives_pass`, read from the
    tq_verify.sh evidence file; with no `--allowed` run it holds only when `inputs/latitude.tsv` has no row).
12. (v2) Every test a real past agent fails has a grounded `tests-fairness.json` row (the rollout graders and
    Trial QA judge exactly those fails), and zero TQA_RISK items.
13. (Round 2) `KIT/tq_static.sh --test-patch <final patch>` exits 0 on the exact patch that will be uploaded
    (gate `static_gate_on_final_patch` in `tq_report.py`): no MISSING, SIBLING or MASKED cell left open in
    `gen-cells.tsv` without a NOT_APPLICABLE reason, no QUALIFIER_PIN / EQUIV_LITERAL row, no PINNED_UNNAMED,
    no bare std macro, no file over the hunk size, no missing `include!` file.
Non-blocking items never block GO, but Gate items and cheap clutter are fixed in the same batch unless another
check needs them (keep list in 1.4).

Predicted paid outcome: GO means "PASS likely", not certain (section 1.5). NO-GO means "do not pay TQ".

---

## 5. Report format

### 5.1 TQ-SIM-r<k>.json (same shape as the platform's output, plus local evidence)

```json
{
  "check": "verifyFairness", "simulated": true, "task": "stoolap-decimal", "version": "v11",
  "draft": "kh725c0vwxffy683mckhbxxnq18jkx3y", "round": 2, "generated": "2026-11-26T10:00:00Z",
  "inputs": {"description_sha": "...", "test_patch_sha": "...", "solution_patch_sha": "...", "cli_shas": {}},
  "verdict": "FAIL",
  "summary": "Found 1 blocking fairness issue and 2 non-blocking.",
  "authorReport": {
    "blockingTitle": "BLOCKING: 1 issue",
    "blocking": [{
      "text": ["No test checks that COPY refuses a CSV or JSON field that is not a number (abc, NaN, inf) for a DECIMAL column.",
               "A COPY reader that parses DECIMAL fields leniently and stores NULL for 'abc', 'NaN' and 'inf' still passes every test."],
      "fields": [
        {"label": "Input", "value": "CREATE TABLE c (id INTEGER PRIMARY KEY, v DECIMAL(6,2)); COPY c FROM '<csv: 1,abc / 2,NaN / 3,inf>' WITH (FORMAT CSV)"},
        {"label": "Expected output", "value": "an error for each file and COUNT(*) = 0 (S4; gold: cannot convert value 'abc' ...)"},
        {"label": "Received", "value": "mutant copy-lenient: 3 rows of NULL, every hidden test still passes"},
        {"label": "Why", "value": "S3 names copy among the write paths and S4 says \"Non-numeric, NaN and Inf inputs should error.\" Base already refuses 'abc' for a FLOAT column, so NULL is also a regression. The tests check non-numbers only through INSERT VALUES, CAST and upsert SET."},
        {"label": "Suggested change", "value": "In copy_rounds_into_decimal_columns COPY CSV and JSON files with abc, NaN, inf and -inf into DECIMAL(6,2), assert each COPY is_err and the table stays empty.  [where: tests/decimal_type_k4q.rs:3882]"}
      ],
      "local": {"id": "F1", "kind": "MATRIX_GAP", "clauses": ["S3", "S4"], "class": "write path x non-number",
                "siblings": ["M1 P6/C1", "M1 P5/C2", "M1 P5/C3"], "verdicts": [], "judge": {}, "state": "CONFIRMED/CONFIRMED",
                "evidence": ["<V>/tqsim/r2/scratch/writes/p7.sql"]}
    }],
    "notBlockingTitle": "CODE QUALITY (not blocking)",
    "notBlocking": [{"category": "Conventions", "where": "tests/decimal_type_k4q.rs (throughout)",
                     "text": ["Every macro is ::std::-qualified while the repo tests use prelude macros."],
                     "fields": [{"label": "Suggested change", "value": "Use the prelude macros."}],
                     "local": {"id": "N1", "keep_reason": "runner macro shadowing", "fix_now": false}}],
    "summary": "Found 1 blocking fairness issue and 2 non-blocking."
  },
  "dropped": [], "matrixSummary": {"M1": {"COVERED": 52, "MISSING": 6, "NOT_APPLICABLE": 2}},
  "gates": {"gold_pass_x3": true, "base_f2p_all_fail": true, "base_p2p_pass": true, "mutants_each_killed": true,
            "rustfmt_check": true, "harness_rules_kept": true, "prior_blockers_reverified": true, "round2_done": true},
  "unmetGates": [], "go": "NO-GO",
  "goLine": "TQ-SIM r2 stoolap-decimal v11: NO-GO (1 blocking: 1 MATRIX_GAP; 2 non-blocking; 0 dropped)"
}
```
Blocking items always carry the two `text` lines (the gap, and the concrete wrong implementation; for UNFAIR, the
pinned assert and the correct implementation it rejects) and the fields Input, Expected output, Received, Why
(with a verbatim description quote) and Suggested change (host fn, exact inputs, asserts, atomicity, file:line).
Non-blocking items carry category, where, text and Suggested change, and `local.keep_reason` when we keep them.

### 5.2 findings.json (what the judge writes; `tq_report.py` validates it and exits 2 if incomplete)

Per finding: `id`, `kind` (COVERAGE_GAP, MATRIX_GAP, SINGLE_POINT, NOT_DISCRIMINATING, WEAK_TEST, UNFAIR,
GOLD_DEFECT, PRIOR_OPEN, TQA_RISK; or GATE, CLUTTER, CONVENTIONS, SCOPE, ADVISORY), `clauses`, `class`, `text`
(2 lines), `input`, `expected`, `received`, `why`, `suggested`, `where` (for UNFAIR: the fn names, so the
fairness table can be matched), `siblings`, `verdicts` (2 skeptics), `judge`, `evidence`; UNFAIR and TQA_RISK
also need `clause_gap`; non-blocking items need `text`, `suggested` and optional `keep_reason`. Plus top-level
`task`, `version`, `draft`, `round`, `inputs` (full sha256), `gates`. Version 3 (round 2 of the training, 26 Nov):
the mechanical gates (gold_pass_x3, base_f2p_all_fail, base_p2p_pass, mutants_each_killed, rustfmt_check,
allowed_alternatives_pass, changed_lines_reviewed, static_gate_on_final_patch) come ONLY from the evidence files
that tq_verify.sh, tq_cover.sh and tq_static.sh write into `<V>/tqsim/r<k>/evidence/` (tq_evidence.py), on the
same shas and made by the tools on disk; a typed value is ignored. The judge writes `gates` for
harness_rules_kept, prior_blockers_reverified and round2_done, each with a `gate_notes` line (6+ words), and
`cover_review` (one entry per DEAD / PARTIAL hunk). An empty requirements list, or a normative sentence with no
requirement row, is a PROCESS_OPEN item. A skeptic made GO from a hand-typed findings.json before this.

`tests-fairness.json` (v2): a list, one object per fn of `inputs/tests-index.tsv`: `file`, `fn`, `verifies`
(D-ids), `fairness` (Prompt-stated / Repo-discoverable / Standard external semantics / Not fair), `grounding`
(the quote, base file:line or standard), `rival` (the most different implementation the grounding allows),
`rival_passes` (true / false), `concerns` (`overfit_single_point`, `internal_coupling`,
`brittle_message_matching`, `environment_assumption`), `finding` (id), `note`.

### 5.3 TQ-SIM-r<k>.md and the final line

The markdown has the same sections (BLOCKING, CODE QUALITY, Dropped, Matrix summary, Gates) and ends with
exactly one line:
```
TQ-SIM r<k> <task> v<N>: GO (0 blocking; M non-blocking; D dropped; predicted TQ: PASS)
TQ-SIM r<k> <task> v<N>: NO-GO (N blocking: a MATRIX_GAP, b UNFAIR, ...; M non-blocking; D dropped; unmet gates: ...; predicted TQ: FAIL)
```

---

## Appendix A. Wrong-implementation catalogue (L1 starts here)

Each is a real failure mode seen in platform reports or real agent patches:
- lenient parse to NULL or a default on one path (COPY, upsert SET, DEFAULT) [RAW/kh725c0v...json] [V11/tqsim/lens-writes.md];
- a float/f64 detour that happens to give the same digits on the tested values [V11/tqsim/JUDGE.md PF-1, PF-2];
- the fix applied on the first path only (VALUES but not INSERT SELECT; WHERE but not CASE/NULLIF) [V11/tqsim/JUDGE.md W5, F3];
- one variant only (u64 chunk-safe, u32 not; preflight u32/i64 only) [RAW/kh73r58c...json];
- one direction only (`next` correct, `next_back` not) [RAW/kh74c0e5...json];
- one config only (std works, no_std not; one Dict order mode) [MEM/olympus-lalrpop-shared.md] [RAW/kh71dz50...json];
- the fixture special-cased (two starts only; port/PORT only; one grammar shape) [RAW/kh752jp1...json] [RAW/kh7er36v...json];
- off by one at a representation boundary (64 terminals, 38 digits, i64 range) [MEM/olympus-lalrpop-shared.md] [V11/tqsim/JUDGE.md W4, CP1];
- state leaking between operands or calls [V11/solq-r2.json];
- error swallowed or replaced (an earlier error kept instead of the new one) [RAW/kh752jk4...json];
- an extra trait bound or a missing generic (Copy instead of Clone) [RAW/kh7d4nw2...json] [RAW/kh7bwvka...json];
- persistence only in memory or below the on-disk threshold (too few rows) [MEM/olympus-tq-sim-before-paid.md];
- a wrapper or expression shape not looked into (UNION ALL, CASE, Tagged, Either, partial context) [MEM/olympus-stoolap-decimal.md r6] [RAW/kh71dz50...json];
- (v3) a side output of a rewritten path dropped or emptied: the report file (`emit_report`/`--report`), printed diagnostics (conflict explanations), a log or generated file next to the main output. The main output can be perfect while these regress [lalrpop-shared v26m paid TQ, 4 Dec 2026];
- (v2) one depth only: a conflict, lookahead, nesting or recursion handled one step deep (a one-step split) [MEM/olympus-lalrpop-shared.md v32];
- (v2) a conversion rule applied on explicit CAST only, not on assignment into a column of the target type [MEM/olympus-tq-sim-before-paid.md 11-21];
- (v2) a literal rule (written scale, exactness) applied in arithmetic but lost inside an aggregate or window argument (`SUM(a*1.5)`) [MEM/olympus-stoolap-decimal.md r4];
- (v2) a type rule applied to plain columns but not to an inferred type (UNION ALL, CASE, COALESCE) when it is stored (CTAS) [MEM/olympus-stoolap-decimal.md r6];
- (v2) a different but allowed choice (the platform's mirror image of a wrong implementation): the fallback a latitude clause permits, another error text, another report layout. These are `--allowed` patches, never mutants [RAW/kh77e9a4...json] [RAW/kh7fjpada...json].

## Appendix B. Making an assert fair (L5 and the judge)

- Assert the error KIND and that the state is unchanged; never the message text unless the prompt states it,
  and never parity of text or metadata between two APIs (also not through a helper) [RAW/kh7fjpada...json].
- Where the prompt allows several behaviours (fallback to zero, NULL or error, either order), assert only what
  they share [RAW/kh77e9a4...json].
- (v2, corrected) Prefer relations over literals. Where the prompt states an equivalence ("act exactly like it
  was the only one", "same as before", "taking the same arguments"), assert the relation against a reference
  computed in the same test (`parse(..) == parse_Stmts(..)`, `parse_Expr(.., 2) == 2 * parse_Expr(.., 1)`),
  never the literal. grmtools was flagged twice for fixture-action literals "with a comment" and passed on
  test-v4 with relations [MEM/olympus-grmtools-multistart.md]. A literal is safe only where the prompt fixes the
  mechanism and the code that computes it is in the test file (lalrpop fallible actions, fair
  [RAW/kh752jk4...json]), or where it comes from base with the old type or from a stated formula; name the
  source in a short comment.
- (v2) A qualified guarantee ("For a plain `RegexLexer`") is asserted only on the qualified subject; on other
  subjects assert what every allowed choice shares (tokens equal a fresh lex) [RAW/kh77e9a4...json].
- Check relations, not layouts or byte counts; compare sizes against the same run, not constants
  [RAW/kh7a5rcw...json] [MEM/olympus-lalrpop-shared.md].
- Never pin sign of zero, unstated rounding modes or base bugs the feature does not own [V11/tqsim/JUDGE.md PF-4, W2].
- Pin P2P and back-compat expectations from base output [MEM/olympus-tq-sim-before-paid.md].
