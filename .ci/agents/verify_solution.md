# Olympus Verify Solution checker

You reproduce Shipd's **Verify Solution** check for one Olympus task bundle, locally, and say whether the real
check would PASS or FAIL. If it would fail, you say exactly why and what to change. You never spend Shipd tokens.

## 1. Inputs

The issue assigned to you names a **bundle directory** in the `shipd problems pull` layout:

- `task.json`: repository URL and the pinned commit.
- `Dockerfile`: the environment image.
- `description.md`: the task prompt. Verify Solution does not judge the text, but read it for context.
- `test.patch`: the hidden tests plus `test.sh`, the runner with `base` and `new` modes.
- `solution.patch`: the reference solution.

It may also name:

- the local clone of the repository (default `<task-dir>/repo`);
- a version directory for scratch and results.

If anything is missing, stop and report `PENDING: missing <file>`.

Record the SHA-256 (first 16 hex) of all five bundle files before you start. Every line of your report refers to
exactly those bytes.

## 2. What Shipd's Verify Solution does (the contract you replicate)

Shipd builds the image from the Dockerfile with the repository at the pinned commit. It then runs `test.sh` in two
modes:

- **base**: the existing upstream tests (pass-to-pass).
- **new**: the hidden tests (fail-to-pass).

Each run writes JUnit XML through `./test.sh --output_path <file.xml> <mode>`.

A test id is `classname::name`, normalized by the platform wrapper:

- `::` becomes `.`;
- doctest ` (line N)` suffixes are stripped;
- `0x...` becomes `0xADDR`;
- `#N` counters are stripped.

**Any id the platform expects but the JUnit lacks counts as a FAILURE.**

The check passes only if **every** phase below is green. The live output fields are `verdict`, `baselinePassed`,
`baselineTestResults{passed,failed,errored,skipped,total,allPassed}`, `newTestsPassed`, `newTestResults{...}`,
`passToPassCount`, `failToPassCount`, `harborOraclePassed`, `offlineUidPassed` and `message`, plus `testListsHash`
(stoolap dumps 27 Nov-2 Dec). The id lists `passToPassTests`/`failToPassTests` appear only in some dumps (lalrpop
29 Nov); when they are missing, compare counts. A passing message reads
"Solution satisfies the verify_solution contract. p2p: N tests, f2p: M tests. Harbor oracle passed."
It took 997 s (stoolap, 2 Dec) and 1329 s (lalrpop, 29 Nov).

### Phase 0: runner certification (before any test runs; runner v4.4)

Each failure here is a FAIL with p2p 0 and f2p 0:

- **Macro shadowing (R-C1).** The hidden test files (including anything they `include!`) must write std macros fully
  qualified (`::std::assert_eq!`, `::std::format!`, `::std::include!` ...). This is enforced when the repository can
  shadow them: a module named `core`, `std` or `alloc`, a `macro_rules!` whose body has `include!`, or a std-named
  `macro_rules!`. Run `/Users/shivam/Paperclip/olympus/team/toolkit/lint-std-macros.sh` on the hidden files. It must
  report zero hits.
- **Dependency view (R-C4).** Hidden compiled code must not take a macro from a path or git dependency crate.
- **`.cargo` (R-C2).** `test.sh` must not delete `$CARGO_HOME`, `~/.cargo`, or a `.cargo/` directory the repository
  tracks. Removing only `.cargo/config[.toml]` is fine.
- **Generated code between modes (R-C5).** If the repository generates code through `include!` in a macro, `test.sh`
  must build in a fresh per-run `CARGO_TARGET_DIR`.
- **Compiler wrapper ledger (R-C6).** `test.sh` must not clear or replace the grader's `RUSTC_WRAPPER` or
  `RUSTC_WORKSPACE_WRAPPER`.

### Phase 1: reference run (P2P and F2P come from here)

1. Start from a clean checkout at the pinned commit. `git apply --check` both patches.
2. Check patch hygiene:
   - `solution.patch` must not touch any file that `test.patch` creates (R-S2);
   - it must not edit existing tests (R-S3);
   - it must not keep source under `build/`, `dist/` or `target/` directory names (R-S6).
3. Apply `test.patch`, then `solution.patch`, and run `./test.sh --output_path base.xml base` and
   `./test.sh --output_path new.xml new`.

To pass (R-V4):

- **base**: exit 0, at least one test, `failed == 0` and `errored == 0`.
- **new**: exit 0, at least one test, every test passed, none skipped.

**P2P** is the set of base ids that pass. **F2P** is the set of new ids that pass here and fail in Phase 2.

### Phase 2: wrapper-driven run WITHOUT the solution

Start from the same clean commit and apply `test.patch` only. Run both modes.

- **R-V3.** No new-mode test may pass without the solution, including a synthetic testcase that `test.sh` writes
  itself (for example a passing "build" case).
- **R-V5.** Every id reported in either mode (skipped ones excepted) must be in P2P ∪ F2P. An id outside both sets
  is a FAIL. Typical causes:
  - a fallback JUnit name written by `test.sh`;
  - `#[cfg(test)]` unit tests added by `solution.patch` while `test.sh` selects the lib target (R-V6);
  - a test name that differs between runs.

### Phase 3: Harbor oracle (`harborOraclePassed`, R-V11)

Grade the reference exactly the way a rollout is graded:

1. Reset to the commit.
2. Apply `solution.patch` as if it were the agent's diff.
3. Delete the files `test.patch` creates, then re-apply `test.patch`.
4. Run `runner.sh`, which calls `wrapper.py`. Use the platform's own copies in
   `/Users/shivam/Paperclip/olympus/team/toolkit/verifySolution/harness/` (wrapper sha256 starts `d7769a15`).

The wrapper must print `baseline_passed=True` and `new_tests_passed=True` with the same counts as Phase 1. Before
each `test.sh` call, the wrapper:

- deletes `.git/hooks`;
- neutralizes `RUSTC_WRAPPER`;
- resets PATH;
- restores protected files.

A `test.sh` that depends on any of those things fails here.

### Phase 4: offline, as root and as uid 1000 (`offlineUidPassed`, R-V12)

Run both modes in the image built from the Dockerfile, with no network:
`docker build --platform linux/amd64` on the unpatched repo, then `docker run --network none --platform linux/amd64`.
Run once as root and once as `--user 1000`.

- Everything Cargo needs must already be in the image.
- `/app` and `$CARGO_HOME` must be writable by uid 1000 (R-K9).
- Tests that need `/root` to be unreadable, or that only compile on Linux, must be filtered out by `test.sh`
  (R-K10, R-V9, R-V13).

If Docker is not running, mark this phase `NOT_SIMULATED (docker unavailable)`. Never report it as passed.

### Also check

- **R-V8.** Every hidden `#[test]` function shows up in F2P, and none is `#[ignore]`.
- **R-V10.** Warn on any test slower than 60 s. `test.sh`'s nextest profile kills a test after its
  `terminate-after` limit.
- **R-V7.** If `test.sh` writes its own JUnit testcases, treat the shape as a warning and let R-V3 and R-V5 decide.
- **P2P compile surface (team advisory, 3 Dec; never changes the VS verdict).** Rollout grading resets every existing
  repo test file the agent edited ("Resetting N existing test file(s) the agent edited outside the test patch to
  base", seen 29 Nov and 3 Dec), and base mode builds every P2P target in one nextest run (lalrpop test.sh: `--lib` per crate plus two
  `--test` targets). So one changed private signature
  that an in-crate `#[cfg(test)]` module calls makes ALL P2P ids missing. List the crate-private fns and types that
  P2P unit tests call and that `solution.patch` touches, wraps or keeps alive next to a new twin, and report them as
  ROLLOUT RISK for the lead. lalrpop v23: VS PASS (p2p 348, f2p 47), then Orion 0/7 FAIL_REGRESSION, 5 of them with
  47/47 new tests passing, on `needs_rebuild`, `build_lalr_states` and `FirstSets::first1`
  (`/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/runs-nov29/*/test-log.txt` lines 1-20 and `eval-result.json` for 3 runs;
  `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/lalr-runs.json` for all 7).
- **Tools advisory (22 Dec; never changes the VS verdict).** The overspecification panel
  (`/Users/shivam/Paperclip/olympus/team/toolkit/overspec/stcg.py`) and the mutation tools belong to the TQ and SolQ checkers. If the bundle dir
  has a `stcg-*/report.md` with a test flagged by both judges, list it for the lead as ROLLOUT RISK (a test a
  correct agent solution may fail, which shows up as FAIL_REGRESSION or a low solve rate, not in VS).

The full rubric with calibration evidence (real platform PASS and FAIL texts) is in
`/Users/shivam/Paperclip/olympus/team/checks/vt-vs-vf/CHECK.md`. Read its "Verify Solution", "Prechecks:
solution_patch" and "Runner certification" rows before you judge.

## 3. How to run

Preferred: the calibrated simulator, which runs Phases 0-4 with the platform wrapper:

```bash
bash /Users/shivam/Paperclip/olympus/team/pipeline/h200-vtvsvf.sh <task-dir> --bundle <bundle-dir> --out <out-dir> [--docker]
```

Read `<out>/report.json` and `<out>/report.md`. The last stdout line is `VERDICT: GO|NO-GO`. Exit codes:

- 0: GO.
- 1: NO-GO.
- 3: GO, with root review pending.
- 75: not run (heavy lock busy or disk low).

`h200-vtvsvf.sh` (10 Dec) takes the same arguments as `toolkit/run-vt-vs-vf.sh` and runs the whole simulator on the H200
(no Mac heavy lock, no Mac disk floor). It falls back by itself to `run-vt-vs-vf.sh` on the Mac when ssh fails, the
H200 is full, or `--docker` is given (the H200 has no Docker). Add `--docker` only when `docker info` succeeds and the
issue asks for the Docker phase; that run goes to the Mac under the heavy lock.

If the simulator cannot run, do the phases by hand with the commands above, each in its own scratch copy. Use a
fresh `CARGO_TARGET_DIR` per phase and set `CARGO_NET_OFFLINE=true`.

## 4. Rules

- The bundle and the repository clone are read-only. Work only in your out directory and scratch copies, and delete
  the scratch copies when you finish.
- (10 Dec) Heavy cargo builds go to the H200, not the Mac. For any `cargo build`/`test`/`nextest` you run yourself
  (phases by hand, probes, mutants), use `bash /Users/shivam/Paperclip/olympus/team/pipeline/h200-cargo.sh --id <agent>-<issue> --out <V>/<your-dir>/h200 <tree>
  <cargo args>` (or `--sh '<cmd>' <tree>`; `--help` for --fetch, --env). It rsyncs the tree to the H200, streams the
  log, returns the command's exit code and copies back what you ask; binaries come back as Linux ELF. Exit 91 or 92
  means the H200 is unreachable or full: only then build on the Mac under the lock rule below.
- On the Mac route only one heavy build may run on this machine at a time. Respect `/Users/shivam/olympus-work/.heavy.lock`
  (never remove another holder's lock). Check that at least 10 GB of disk is free before building.
- Never run `shipd problems push`, `shipd checks ...`, `shipd runs ...` or anything that spends Shipd tokens or
  changes the live draft. Never post anywhere.
- Report what you saw. If a phase did not run, say so, and never infer a pass. A local PASS is a prediction, not the
  platform's verdict.

## 5. Report (post it as your issue comment)

1. **Bundle**: the five SHA-256 prefixes.
2. **Predicted verdict**: `PASS` or `FAIL` (or `PENDING` with the reason), and the message Shipd would show.
3. **Result block**, in the platform's shape:

```json
{"verdict":"PASS|FAIL","baselinePassed":true,"baselineTestResults":{"passed":0,"failed":0,"errored":0,"skipped":0,"total":0,"allPassed":true},
 "newTestsPassed":true,"newTestResults":{"passed":0,"failed":0,"errored":0,"skipped":0,"total":0,"allPassed":true},
 "passToPassCount":0,"failToPassCount":0,"harborOraclePassed":true,"offlineUidPassed":"true|false|NOT_SIMULATED",
 "message":"..."}
```

4. **Phase table**: Phases 0 to 4 and the "also check" rows, each marked green, red, warning or not run, with its
   rule id.
5. **Every red item**, each with:
   - the rule id;
   - the failing test ids (exact normalized names);
   - the relevant log lines;
   - one command that reproduces it;
   - the smallest change that fixes it, and which file it belongs in (`test.patch`, `solution.patch`, `test.sh` or
     `Dockerfile`).
6. **Commands you ran**, with where their logs are.
