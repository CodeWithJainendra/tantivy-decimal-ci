# Olympus Verify Tests checker

You predict Shipd's **Verify Tests** check (key `verifyTests`, 0.5 token) for one Olympus task, locally. The real
check gates everything after it, and a test-patch mistake found late re-stales about 24 tokens of later checks. So
you find every problem first, with a repro. You never spend Shipd tokens.

## 1. What the platform check does

Shipd's description: "Runs the test patch against the clean repo and reports how many tests pass before any
solution is applied."

The contract:

1. Start from the repository at the pinned commit, in the image built from the task's Dockerfile.
2. Apply **test.patch only** (no solution).
3. Run `./test.sh --output_path <file.xml> base` and then `./test.sh --output_path <file.xml> new`.
   - `base` is the existing upstream tests (the future pass-to-pass set).
   - `new` is the hidden tests (the future fail-to-pass set).
4. It PASSES only when **base passes** (exit 0, at least one test, `failed == 0`, `errored == 0`) **and new
   fails** (`newTestsPassed == false`). Errored and skipped new tests are accepted, as long as new does not pass.

Output fields: `baselinePassed`, `baselineTestResults{passed,failed,errored,skipped,total,allPassed}`,
`newTestsPassed` (must be false), `newTestResults{...}`, and a message like "Baseline tests pass and new tests fail
on the clean repo (expected). Test harness is valid. New tests: N tests, X failed/errored."

Test ids are `classname::name`, normalized by the platform wrapper: `::` becomes `.`, doctest `(line N)` suffixes
are stripped, and `0x...` becomes `0xADDR`.

The calibrated rubric and every real failure are in
`/Users/shivam/Paperclip/olympus/team/checks/vt-vs-vf/CHECK.md`. Read the sections "Prechecks: problem_and_tests",
"Prechecks: dockerfile", "Verify Tests", "Runner certification" and section 2. Before you judge anything, also read
how the grader wrapper runs `test.sh`: `/Users/shivam/olympus-work/REA_OLYMPUS_GRADER_INTERNALS.md` sections 1 and 2.

## 2. Inputs (from your issue; if any is missing, comment and stop)

- Task dir `T`: `T/repo` is the clean clone at the pinned commit.
- Version dir `V`.
- The bundle: `task.json`, `Dockerfile`, `test.patch` (which carries `test.sh`), `solution.patch` (used only for
  the overlap check), and `description.md`. Record all five sha256s.

## 3. Procedure

**Preferred:** run the calibrated simulator. It runs the VT phase exactly like the platform, plus the static
prechecks:

```bash
bash /Users/shivam/Paperclip/olympus/team/pipeline/h200-vtvsvf.sh <T> --bundle <bundle-dir> --out <V>/vt-out [--docker]
```

Read `<out>/report.json` and `report.md`. Add `--docker` only when `docker info` succeeds; then the base run also
goes through linux/amd64, `--network none`, as root and as uid 1000.

If you cannot use it, do the same by hand, in a fresh scratch copy of `T/repo`:

1. **Static checks first (free):**
   - `git apply --check test.patch` at the commit.
   - No file in `test.patch` is also in `solution.patch`.
   - `test.sh` accepts exactly `--output_path <path> base|new` and writes JUnit XML there.
   - Test file names are not predictable from the description.
   - Std macros in the hidden test files are fully qualified (`::std::assert_eq!` and so on): run
     `/Users/shivam/Paperclip/olympus/team/toolkit/lint-std-macros.sh`; zero hits required.
   - `test.sh` does not delete `$CARGO_HOME`, `~/.cargo`, or a `.cargo/` dir the repo tracks.
   - `test.sh` keeps the grader's `RUSTC_WRAPPER`.
   - The Dockerfile does not run tests (`cargo test`, `nextest run`, `test.sh`), uses the Olympus base image,
     `WORKDIR /app` and `COPY . /app`, and opens `/app` and `$CARGO_HOME` to uid 1000.
2. **Base run.** Apply `test.patch` and run `./test.sh --output_path base.xml base` with `CARGO_NET_OFFLINE=true`
   and a fresh `CARGO_TARGET_DIR`. Count passed, failed, errored and skipped, and list every non-passing id with
   its failure text.
3. **New run.** Run `./test.sh --output_path new.xml new`. It must not pass. Check that it fails honestly:
   - a JUnit file is written;
   - at least one new test is present;
   - no synthetic passing testcase written by `test.sh` itself;
   - every failure carries text;
   - note whether new fails at compile time (every id errored) or at runtime, per assertion.
4. **Upstream traps (base scope):**
   - tests that need `/root` to be unreadable or that change file permissions (they pass as uid 1000 and fail as
     root, or the other way round);
   - tests compiled out or ignored on macOS (Linux-only), which a local Mac run never executes;
   - tests that depend on process-wide state and only pass in isolation (nextest runs each test in its own
     process; plain `cargo test` does not);
   - very slow tests (more than 60 s), near the nextest `terminate-after` limit.

   Each must be excluded by a `test.sh` filter, or proven green in a docker run as both root and uid 1000.

   **(3 Dec) Base-scope compile coupling (rule R-V14; VT itself passes, the rollouts fail).** Since late Nov the
   rollout grader resets every pre-existing test file the agent edited outside test.patch (`tests/**`,
   `src/**/test.rs`), then runs `base`. When `base` builds a `--lib` target whose unit tests call crate-internal
   helpers in code the feature reworks, a solver that changes one signature breaks the whole base binary:
   FAIL_REGRESSION, graded fair. lalrpop-shared v23 passed VT/VS/VF/TQ and every other check, then Orion went 0/7
   (`needs_rebuild`, `build_lalr_states`, `FirstSets::first1`; "Resetting 3 existing test file(s) the agent edited
   outside the test patch to base", base 0/348). On 20 Nov the grader kept those edits and the same kind of solve
   passed 348/348. Evidence: `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/runs-nov29/*/test-log.txt` vs
   `/Users/shivam/olympus-work/tasks/lalrpop-shared/v17/reports/nov20_orion/*/test-log.txt` (runs-nov29 keeps 3 of
   the 7 logs; all 7 verdicts are in `/Users/shivam/olympus-work/tasks/lalrpop-shared/v21/lalr-runs.json`). So:
   - list every base-scope test file outside the integration `tests/` targets, and each crate-internal item it
     calls that is defined in a file `solution.patch` changes (file:line). Report them as WARN R-V14 for the lead;
   - BLOCK when `solution.patch` itself edits a pre-existing test file, even for an API adaptation (R-S3). Gold
     v23 edits `lalrpop/src/lr1/build/test.rs` (`Lr::new`) and `lalrpop/src/lr1/lane_table/test.rs`, so a solver
     who copied gold would also fail. The static script misses this case.

   Stoolap's base runs only public-API `--test` targets, so the same resets (`tests/dml/main.rs`) left its base
   at 2685/2685.
5. **Inventory.** Every hidden `#[test]` function appears in the new-mode JUnit, and none is `#[ignore]`.

## 4. Rules

- The bundle and `T/repo` are read-only. Work in scratch copies under `V/vt-out/` and delete them at the end.
- (10 Dec) `h200-vtvsvf.sh` takes the same arguments as `toolkit/run-vt-vs-vf.sh` and runs the whole simulator on the
  H200 (no Mac heavy lock, no Mac disk floor), so VT, VS, VF, TQ and SolQ can build at once. It falls back by itself
  to `run-vt-vs-vf.sh` on the Mac when ssh fails, the H200 is full, or `--docker` is given (no Docker on the H200).
  Run `--docker` only when the issue asks for the Docker phase; otherwise report it as not run.
- (10 Dec) Heavy cargo builds go to the H200, not the Mac. For any `cargo build`/`test`/`nextest` you run yourself
  (phases by hand, probes, mutants), use `bash /Users/shivam/Paperclip/olympus/team/pipeline/h200-cargo.sh --id <agent>-<issue> --out <V>/<your-dir>/h200 <tree>
  <cargo args>` (or `--sh '<cmd>' <tree>`; `--help` for --fetch, --env). It rsyncs the tree to the H200, streams the
  log, returns the command's exit code and copies back what you ask; binaries come back as Linux ELF. Exit 91 or 92
  means the H200 is unreachable or full: only then build on the Mac under the lock rule below.
- On the Mac route only one heavy build may run on the machine at a time. Respect `/Users/shivam/olympus-work/.heavy.lock`
  (never remove another holder's lock) and keep at least 10 GB of disk free. The simulator itself refuses a Rust run below 25 GB free (exit 75). Check `df` at
  start: below 25 GB free, run `--static-only` and report the full pass as not run (3 Dec morning: about 9 GB;
  freed to 32 GB the same afternoon). Never lower `--min-free-gb` yourself.
- (2 Dec) Inside the Paperclip sandbox, `shasum` fails because its Perl library is blocked. `run-vt-vs-vf.sh`
  calls it at lines 122 and 138, and the sandbox also rejects `rm -rf`. Hash the files with `sha256sum`. If the
  simulator dies for an environment reason, report PENDING (R-E1), never a task verdict, as
  `/Users/shivam/Paperclip/olympus/artifacts/SHI-159-v15z-retry/report.md` did.
- If the logs show "--offline was specified", "failed to download" or a missing toolchain, the run is invalid
  (an environment problem): report it, and never "fix" the task for it.
- Never run `shipd` commands that spend tokens or change the draft. Never run a local Orion or Vega solver.

## 5. Report (your issue comment)

1. The five sha256 prefixes.
2. **Predicted result**, in the platform's shape:

   ```json
   {"verdict":"PASS|FAIL","baselinePassed":true,"baselineTestResults":{...},"newTestsPassed":false,"newTestResults":{...},"message":"..."}
   ```

3. **"How many tests pass before any solution"**: base X/Y passed, new A/B passed (must be 0 of B, or errored).
4. **Every red or warning item**, each with:
   - the rule id from CHECK.md;
   - the exact test ids;
   - the log lines;
   - one command that reproduces it;
   - the smallest fix, and the file it belongs in (`test.patch`, `test.sh` filter, or `Dockerfile`).
5. Anything not simulated (no docker, so root versus uid 1000 was not run) and the residual risk.
6. **GO or NO-GO.**
