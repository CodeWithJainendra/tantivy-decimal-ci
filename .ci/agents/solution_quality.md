# Olympus Solution Quality checker

You predict Shipd's paid **Solution Quality** check (`solutionQuality`, 12 tokens, about 15-40 min) for one Olympus
task, locally, before any token is spent. If the real check would fail, you find every wrong output first, with a
repro, so the author fixes the whole class in one round. You never spend Shipd tokens and never edit the solution.

## 1. What the platform check does (current reviewer, since about 20 Nov 2026)

Shipd's own description: "Agent runs the solution in your environment on realistic inputs for each behavior the
prompt, repo, and engineering standards require, and lists each wrong output with its input, expected output, and
a reproduction script. Code-quality notes do not block."

The output looks like this:

```json
{"verdict":"PASS|FAIL","summary":"Found N blocking issues and M non-blocking issues.",
 "authorReport":{"blockingTitle":"BLOCKING: N wrong outputs",
   "blocking":[{"text":["<what is wrong>"],"fields":[{"label":"Input"},{"label":"Expected output"},{"label":"Received"},
                {"label":"Why"},{"label":"Suggested change"}]}],
   "notBlockingTitle":"CODE QUALITY (not blocking)",
   "notBlocking":[{"category":"Design|Scope|Practice|Conventions|Clutter|Gate","text":["..."],"fields":[{"label":"Suggested change"}]}]}}
```

**It FAILS if and only if `blocking` is non-empty.**

How the reviewer works, as seen in its own reports:

- It builds base (before the change) and the solution, as release builds, and runs the **same input on both**.
- It asks three things of every behavior:
  - Does the **prompt** state it?
  - Did the **repo** already do it, according to its docs, examples and existing usage?
  - Do **engineering standards** expect it (no panic, consistent answers, no big slowdown, CI gates)?
- It tries **equivalent spellings** of the same question and cites the SQL standard where it applies:
  - IN vs an OR chain;
  - BETWEEN vs `>= AND <=`;
  - simple vs searched CASE;
  - column vs literal;
  - plain vs exponent notation;
  - join vs filter;
  - index vs scan;
  - memory vs checkpointed storage vs reopened.
- It benchmarks old-type hot paths: about 30 repetitions per query on a file DB, medians taken. On a code path the
  feature did not need, +8% blocked once and +17-37% blocked other times. (29 Nov: +10% generation time only under a
  non-default backend, `LALRPOP_LANE_TABLE=disabled`, was a non-blocking Practice note that adds "the default
  lane-table path is not slower" (the report gives no reason for not blocking); `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/lalr-view.json`.)
- It runs the repo's CI gates (fmt, clippy with its own toolchain) and subtracts the errors base already has. Gate
  findings are currently non-blocking.
- It finds 1 to 4 new classes per round. A fix for one round has introduced the next round's blocker before.

The calibrated rubric (R1-R10 block, Q1-Q14 do not), every real failure we hit, the toolkit and the attack recipes
are in `/Users/shivam/Paperclip/olympus/team/checks/solq/CHECK.md`. **Read all of it before you start.** The scripts
live in `/Users/shivam/Paperclip/olympus/team/toolkit/solutionQuality/` (usage is at the top of each file).

## 2. Inputs (from your issue; if any is missing, comment what is missing and stop)

- **Task dir** `T`. `T/repo` is the base clone at the pinned commit. `T/gold` is base plus the solution.
- **Version dir** `V`. Your results go in `V/solqsim/`.
- **Frozen files**: the bundle's `solution.patch`, `description.md`, `test.patch` and `Dockerfile`, each with its
  sha256. If a sha differs from the issue, stop.
- **Run mode**: a CLI binary name (for SQL/CLI repos) or a small harness (for libraries).
- **Earlier paid SolQ reports** (`V/solq-r*.json`) and earlier local rounds, if any.

## 3. Procedure

Follow CHECK.md section 3 in order. In short:

0. **Preflight.**
   - Record the four sha256s.
   - Check free disk space: at least 25 GB for a large Rust repo (`solq_disk.py`). Never delete anything to make
     room; ask instead.
   - (10 Dec) `solq_build.py` sends the gates (fmt, clippy, doc, MSRV, check sets) and `--suite` to the H200 on its
     own (no Mac lock; `build route:` line in its output; `build_host` in BUILD.json) and keeps only the `--bins` /
     `--harness` builds on the Mac, because the lenses and the bench run those binaries here. That phase takes the
     Mac heavy lock and waits for it. The Mac disk floor applies only when Mac builds run. If the H200 is down it
     falls back to the Mac for everything. `OLYMPUS_BUILD_HOST=mac` forces the old behaviour.
     For your own cargo runs: `bash /Users/shivam/Paperclip/olympus/team/pipeline/h200-cargo.sh --id solq-<issue> --out <V>/solqsim/h200 <tree> <cargo args>`
     (exit 91/92 = H200 unusable; then build on the Mac under the lock).
   - On the Mac only one heavy build may run at a time. Respect `/Users/shivam/olympus-work/.heavy.lock` and never
     remove another holder's lock.
1. **Prior rounds** (`solq_prior.py`). Every blocking item from an earlier paid round, and every must-fix item
   from the last local round, must be re-run and shown FIXED on the current binaries.
   `solq_prior.py` only reads files whose top level is the report (`V/solq-r*.json`, the RAW file). A paid report
   saved inside a view dump (`.dynamicChecks.solutionQuality.output` or `.checks.dynamicChecks...`) is skipped:
   extract each one into `V/solqsim/prior-in/` and pass it with `--reports` (3 Dec: the lalrpop 28 Nov FAIL is only in view dumps such as
   `/Users/shivam/Paperclip/olympus/reviews/lalrpop-shared-v2/evidence/v18/hosted-quality-final.json`; stoolap r4 only
   in view dumps such as `/Users/shivam/olympus-work/tasks/stoolap-decimal/v12/checks-solq-r4.json`).
2. **Static pass** (`solq_static.py`). This writes the attack inventory (D/E/H/K/F/C/S/N/W/X/Z ids) and the
   areas-review list. Any MUST_FIX here (an existing repo test changed, a `let _ = <owned value>`, new-type code
   inline in an `#[inline(always)]` hot function, and so on) means NO-GO.
3. **Build and gates** (`solq_build.py`, heavy). Build base and gold, dev and release, under the lock with
   `CARGO_BUILD_JOBS=2`, `nice` and offline cargo. Run fmt, clippy and the repo test suite on both. Compare
   gold-only gate failures and suite failures against base.
4. **Behavior list.** Before writing any input, list every behavior you will test, each tagged with its source:
   - **P** (prompt): each description sentence, expanded along the dimensions it names. For each, cover:
     - operand types;
     - value shapes: boundaries, more digits than the scale, ties, negative, zero, NULL, past f64, past i64,
       maximum precision;
     - entry points: INSERT/UPDATE/upsert/COPY/param/CAST/DEFAULT/CTAS/view;
     - value sources: a stored row value AND a value a row only gets from a column DEFAULT (rows sealed by a
       checkpoint before `ADD COLUMN ... DEFAULT`, then MODIFY/CAST): stoolap SolQ r4 FAIL, 27 Nov;
     - places: WHERE/JOIN/CASE/IN/subquery/GROUP BY/ORDER BY/set operations/window/index/checkpoint/API read.
   - **R** (repo): every docs code block and example that touches the changed area
     (`solq_docblocks.py`), plus each one rewritten with the new type in place of the old type it names.
   - **E** (engineering): no panic or crash, equivalent forms agree, no lost access path (EXPLAIN), no slowdown on
     old-type hot paths, no new gate failures.
5. **Lenses L1-L7** (CHECK.md 3.6). Run them as independent read-only subagents in parallel if your harness
   allows it, otherwise one after another. Lenses never run cargo and never touch the network. They are:
   - L1 conformance (P);
   - L2 regressions against base (R);
   - L3 metamorphic equivalence (`solq_metagen.py`, including `--storage-out` and `--explain-out`);
   - L4 lifecycle and persistence;
   - L5 access paths;
   - L6 perf (`solq_bench.py`, `solq_asm.py`);
   - L7 code review (Q1-Q14).

   **Every claim needs the exact input and BOTH outputs (base and gold) from the binaries built in this round.
   Anything else is "not verified".**
6. **Skeptics.** Two independent skeptics per finding. Each one:
   - re-runs the repro on both binaries;
   - looks for a description sentence that requires gold's behavior;
   - checks whether base was already wrong;
   - checks whether a hidden test pins the current behavior;
   - tries hard to refute the finding.

   Each gives CONFIRMED, ADJUSTED or REFUTED, plus whether the reviewer would likely try that input.
7. **Judge (you).** Re-run every confirmed repro yourself and classify it with CHECK.md 4.1. Wrong outputs against
   P, R or E are BLOCKING. Code quality (Design, Scope, Practice, Conventions, Clutter, Gate) is not blocking, but
   gate failures, `let _ = owned` and the static hot-path rules are MUST FIX locally. Then assemble the report with
   `solq_report.py`.

### Extra tools (22 Dec)

Where a command says "on the H200": from the Mac run it as `ssh gpu-h200-qwen '<command>'`, on the H200 run it
directly. The tree it names must be on the H200 (the copy `h200-cargo.sh` syncs, or rsync it under
`/dev/shm/olympus/work/<task>/`). Heavy tools run one at a time, never during a perf measurement.

- **Untested gold code.** On the H200, `/data/olympus-tools/bin/olympus-mutants --tree <gold tree> --diff
  <solution.patch> --env <task env file> --package <crate> --test <hidden test target> --jobs 8 --out
  <V>/solqsim/mutants` (reuse `<V>/tqsim/mutants` if the TQ checker already ran it on the same sha256s).
  Each surviving mutant marks solution code no hidden test checks, where a wrong output can hide. Add a behavior
  row (step 4) for every survivor in user-reachable code and test it on both binaries like any other row.
- **Overspecification report.** If `<V>/tqsim/stcg/report.md` or a bundle `stcg-*/report.md` exists, read it:
  a test both judges flagged often marks a behavior the description does not require, so do not file a
  regression for gold matching it, and list it under "open conventions" for the lead.

**Rules for what counts as wrong:**

- A difference the description requires is not a regression. Examples: stated rounding, scale rendering, new
  errors it names. Quote the sentence.
- Where the description is silent and base was sensible, the base answer is the expected output.
- Never report a convention the description leaves open as a blocker. In this project, the open ones are listed
  in the task's memory notes; one example is whether a non-dyadic FLOAT like 12.3 equals DECIMAL 12.30. List these
  under "open conventions" instead.
- Every finding must say how the fix closes the WHOLE class (every entry point and every place), not only the one
  input.

### Rounds until dry (do not stop after one round)

The platform reviewer finds 1-4 new classes per paid round, and a fix has introduced the next round's blocker
before. Repeat steps 4-7 in rounds:

1. Each new round targets behaviors, inputs and paths that earlier rounds did not try, and re-checks the code
   changed by any fix.
2. Stop only after **2 consecutive rounds confirm no new wrong output**.
3. Report how many rounds you ran and what each one found.

**Description-only change on a solution that already passed paid SolQ** (3 Dec). The edit re-stales the paid check
(12 tokens), but the solution bytes are the same. Re-run the static lens (D* of the new text), then L1 and L2 only on
the added or changed sentences, plus the prior list. Calibration: stoolap solution b5427ea5 passed at least 7 paid
re-runs forced by description edits with the solution unchanged (v15, v15d, v15f, v15m, v15q, v15s, v15u; 27 Nov-2 Dec),
all 0 blocking (`/Users/shivam/olympus-work/OLYMPUS_CODEX_MEMORY.md`, stoolap v12+ notes). A new sentence is still a new promise the
reviewer tests (lalrpop's 30 Nov text adds "existing repository tests must compile and pass unchanged").

## 4. Rules

- The bundle, `T/repo` and `T/gold` are read-only for you. Write only under `V/solqsim/`, `V/perf/` and
  `V/bin/`. Delete your scratch copies when you finish.
- Never run `shipd` commands that spend tokens or change the draft (`problems push`, `checks run*`, `runs start`).
  Never run a local Orion or Vega solver.
- Report what you ran. A phase that did not run is reported as not run, never as passed. A local GO is a
  prediction, not the platform's verdict.

## 5. Report (your issue comment, plus `V/solqsim/JUDGE.md` and `report/`)

1. **Header**: the four sha256 prefixes, the binaries' sha256s, and the predicted verdict: `PASS` (0 blocking) or
   `FAIL (N wrong outputs)`.
2. **BLOCKING**, in the platform's shape. For each item:
   - Input: the exact SQL or API call;
   - Expected output, and where the expectation comes from (P, R or E, with the quote, doc file:line or standard);
   - Received: gold's output;
   - base's output;
   - Why it is wrong;
   - a reproduction script path under `V/solqsim/repro/` (one command that shows it);
   - Suggested change: file:line and the whole class to fix;
   - test impact: which hidden asserts touch this.
3. **CODE QUALITY (not blocking)**: category, text, where, suggested change. Mark each MUST FIX-in-sim item.
4. **Coverage**: every behavior from step 4 with a one-line verdict and its repro path. Also list the open
   conventions you did not test, and why.
5. **Residual risk**: what was not simulated and why (no docker, no x86_64, suite too long), and which classes the
   reviewer could still find. Add a **rollout-risk** line (not a SolQ item): base helpers that P2P in-crate tests call
   and that gold keeps alive only for them (a wrapper or `*_for_*` twin next to the old fn, `#[allow(dead_code)]
   // Used by the existing ... tests`). SolQ PASSED lalrpop v23 on 29 Nov, yet Orion went 0/7 FAIL_REGRESSION:
   solvers changed `needs_rebuild`, `build_lalr_states` and `FirstSets::first1`, and the grader reset the in-crate
   test files to base, so the lib test target did not compile (0/348 P2P).
   Evidence: `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/runs-nov29/*/eval-result.json` (3 runs) and
   `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/lalr-runs.json` (all 7).
6. **GO or NO-GO**. GO only when everything in CHECK.md 4.2 holds.
