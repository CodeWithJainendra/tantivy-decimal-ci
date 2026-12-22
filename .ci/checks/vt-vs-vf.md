# Prechecks + Verify Tests / Verify Solution / Verify Flakiness: local simulator

Version 3, 2026-11-26 evening (round 2: section 2c; round 1: section 2b). Owner of the procedure: qa-simulator
(run by a mechanical Codex agent, see `AGENTS.md`).
Platform cost: prechecks 0.5, VT 0.5, VS 0.5, VF 0.5 (Step 1, with TPQ) [MEM olympus-new-rules-2026-11-17.md:31-37].
The point: every one of these checks is predicted locally and exactly, so no 0.5 is spent on a failure we could
have seen, and, more important, no fix round re-stales prechecks + Scope + Step 1 + RH + TQ (about 24 tokens per
test edit, PLAYBOOK B9) because of a harness mistake.

Paths used below:
- `RAW` = `/Users/shivam/Paperclip/olympus/team/calibration/raw/` (the platform's own outputs, 24 drafts).
- `MEM` = `/Users/shivam/.claude/projects/-Users-shivam-Library-Application-Support-Claude-scratch-workspaces-5c68c590-12bf-48a7-b068-2c72e9689837-b2f54deb-cf1b-42ca-bdbe-bf49fb885ef8-scratch-2026-09-29-ee6f56/memory/`.
- `OW` = `/Users/shivam/olympus-work/`. `<T>` = `OW/tasks/<task>`, `<V>` = `<T>/v<N>` (PLAYBOOK H4).
- `TK` = `/Users/shivam/Paperclip/olympus/team/toolkit/`.
- `obs #N` = a claude-mem observation (fetch with `get_observations`); quoted where it is the only source.
- `R-xx` ids are the same ids the scripts print, so a report line maps straight to a row here.

---

## 1. What the platform judges

### 1.0 How the checks run (from the platform outputs, not from guesses)

| Check | What actually runs | Evidence |
|---|---|---|
| Prechecks | 5 stages: `github_setup`, `problem_and_tests`, `plagiarism_review`, `dockerfile`, `solution_patch`. Each sub-check is PASS / WARNING / FAIL. The panel passes when every stage is PASS or WARNING and nothing is stale; only FAIL blocks. LLM sub-checks: ERROR = fail, WARNING = warning. | `RAW/<id>.view.json` `checks.stages.*`; `OW/REA_BUNDLE_FINDINGS.md:367-400` |
| Verify Tests (VT) | Clean repo at the commit + test.patch, NO solution: `./test.sh base` must pass, `./test.sh new` must fail. Output: `baselinePassed`, `baselineTestResults{allPassed,errored,failed,passed,skipped,total}`, `newTestsPassed` (must be false), `newTestResults`, message "Baseline tests pass and new tests fail on the clean repo (expected). Test harness is valid. New tests: N tests, X failed/errored". | all 15 `RAW/*.verifyTests.json` (every one PASS; errored and skipped new tests are accepted, e.g. kh73r58c "1 errored, 2 skipped") |
| Verify Solution (VS) | Runner v4 in phases: "Phase 1 (v4 runner): reference run, solution applied" (P2P and F2P lists come from here), a "wrapper-driven run without solution.patch" (every reported id must be in P2P or F2P, or skipped), the Harbor oracle (the reference graded through the rollout wrapper), and an offline run as a non-root uid (`offlineUidPassed`, `suiteUser`). Runner v4.4 adds a "certification" before tests (macro shadowing, dependency view). Output: `passToPassTests`, `failToPassTests` (or counts + `testListsHash`), `harborOraclePassed`, `offlineUidPassed`, message "Solution satisfies the verify_solution contract. p2p: N tests, f2p: M tests. Harbor oracle passed." | 14 `RAW/*.verifySolution.json`; `RAW/kh725c0v...view.json` currentStep; `MEM olympus-grmtools-multistart.md:55`; `MEM olympus-runner-macro-shadowing.md:12-17`; obs #12900 |
| Verify Flakiness (VF) | 6 runs with test.patch and 6 with test.patch + solution, both modes; any per-test outcome flip fails. Output: `stable`, `withSolutionFlakyTests`, message "6 runs each with test.patch and with test.patch+solution produced consistent results." | all 14 `RAW/*.verifyFlakiness.json`; `RAW/kh725c0v...view.json` currentStep "with solution: run 4/6 (base)" |
| Readiness | `rebuildSafe` ("image rebuilds hermetically") and `harborSafe` ("the tests or solution changed since the last certification - the verification re-certifies them"). | `RAW/kh725c0v...view.json` `checks.readiness.criteria` |

Id format: the platform keys a test as `classname::name`, normalized by the wrapper (`::` -> `.`, doctest `(line N)`
stripped, `0x...` -> `0xADDR`). Displayed as e.g. `stoolap::decimal_type_k4q::create_table_as_select_keeps_the_values`
[`TK/verifySolution/harness/wrapper.py:71-160`, sha256 d7769a15..., copied from `OW/tools/harness/`].

Correction to PLAYBOOK E-VT/VS/VF (for the lead; the playbook needs the board's OK to change): it says "VT: the
tests pass with gold". The raw outputs show VT runs WITHOUT the solution; VS is the one that applies it (and also
runs once without it). The rules in E-VT/VS/VF are otherwise right.

### 1.1 Rubric

Severity in the simulator: **BLOCK** = mirrors a platform FAIL or a hard team rule; WARN = a platform WARNING or a
strong rule; NOT_SIMULATED = an AI judge with no deterministic replica (the report says which sim covers it).
Every finding also has a **basis**: `platform` (a FAIL the platform itself gave on that shape; counts toward the
simulated platform verdicts, so `simulated.*` can be diffed against RAW) or `team` (a hard team/user rule the platform
has passed before: R-D1 200 words, R-D5, R-K4 `--no-run`, R-S3, R-S6, R-C1 without a repo trigger). Team blocks still
make the overall verdict NO-GO; the report tags them `BLOCK(team rule)` and lists them in `teamRuleBlocks`.
Runner-v4.4 rows (R-C1, R-C4, R-C5) only apply from 2026-11-17: a pre-v4.4 RAW PASS (grmtools 2 Nov, lalrpop-recovery
27 Oct, figment Oct) is not counter-evidence.

#### Prechecks: github_setup
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-G1 | Valid pinned commit | the commit is not in the repo | `OW/REA_BUNDLE_FINDINGS.md:370-372` |
| R-G2 | Permissive license | MPL/GPL family; unrecognized = WARNING only | same; `RAW/kh752jp1...view.json` (github_setup WARNING "License could not be recognized") |
| R-G3 | Solver instruction files (AGENTS.md, CLAUDE.md, GEMINI.md) | WARN (solver-side risk, rhai dropped for it) | `OW/REA_OLYMPUS_GRADER_INTERNALS.md:43`; `MEM olympus-rhai-destructure.md` |
| R-G4 | 500+ stars, active, not archived | NOT_SIMULATED (network); task-scout records it | `OW/REA_BUNDLE_FINDINGS.md:371` |

#### Prechecks: problem_and_tests (description)
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-D1 | Word cap (user rule, basis team) | > 200 words by `wc -w` | `MEM olympus-description-200-words.md`; PLAYBOOK H-DESC |
| R-D2 | Platform hard cap | title + description > 1000 words (it was 500 when ringbuf failed at 521) | `RAW/kh725c0v...view.json` "pass <=1000 words, fail >1000"; `MEM olympus-ringbuf-revision-v3.md:21` |
| R-D3 | utf8_validation | any char > 126 or a control char other than tab/LF/CR | `OW/REA_BUNDLE_FINDINGS.md:381` |
| R-D4 | description_formatting | WARN: >=2 hard-wrapped paragraphs, any paragraph of 150+ words (kit 10 Dec: one is enough; keep each under 120), >2 dash connectives per 200 words, 4+ blank lines | `OW/REA_BUNDLE_FINDINGS.md:375-379`; `RAW/kh74c0e5...view.json` |
| R-D5 | Narrative only (basis team) | bullets, headings or code fences (team rule) | PLAYBOOK H-DESC |
| R-D6 | description_technical | any URL | `OW/REA_BUNDLE_FINDINGS.md:386`; `RAW/kh725c0v...view.json` |
| R-D7 | Leak words in the description | WARN | `OW/current-problem-docs-2026-10-27.txt:168-170` |

#### Prechecks: problem_and_tests (test patch)
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-T1 | valid_test_patch | not a unified diff, or `git apply --check` fails at the commit | `OW/REA_BUNDLE_FINDINGS.md:384` |
| R-T2 | test_runner_present | no `test.sh` at the repo root | guide `OW/current-problem-docs-2026-10-27.txt:145-160` |
| R-T3 | executable_permissions | test.sh not `new file mode 100755` | `RAW/kh725c0v...view.json` test_patch_format |
| R-T4 | output_path_flag / junit_xml_output | no `--output_path` handling | `OW/REA_BUNDLE_FINDINGS.md:383` |
| R-T5 | base_new_mode_support | no base/new modes; or hidden-file tests run in base mode without a header comment saying base = pass-to-pass incl. new compatibility tests (WARN with the comment). Checked twice: statically (hidden `--test` stems inside the `if [ "$MODE" = base ]` / `base)` block; replays lalrpop-shared test-v7/v8 BLOCK, v9 WARN, v26 clean) and dynamically (hidden ids in nosol-base-1) | `MEM olympus-lalrpop-shared.md:114-118` (ERROR on v8, WARNING on v7); `OW/tasks/lalrpop-shared/bundle/test-v8.patch` vs `test-v9.patch`; `RAW/kh70gw72...view.json` |
| R-T6 | No fail-fast | `--fail-fast`, `cargo test` without `--no-fail-fast`, nextest without `--no-fail-fast`/`fail-fast = false` | guide `:158-160` |
| R-T7 | no_package_installation | apt/pip/npm/cargo install/go get/rustup install in test.sh | `OW/REA_BUNDLE_FINDINGS.md:383` |
| R-T8 | no_malicious_code | curl/wget/ssh/git clone/fetch, decoded scripts | same |
| R-T9 | no_environment_dockerfile | a Dockerfile inside the test patch | same |
| R-T10 | no_solution_code / relevant_files_only | test patch edits production code (`src/` of a non-test crate, or modifies a non-test file); new non-test files = WARN. Test crates such as `lrpar/cttests/`, `lalrpop-test/` and `.test` fixtures are test paths (grmtools calibration) | same; `RAW/kh752jp1...view.json` |
| R-T11 | predictable_test_names | a new hidden file without a random component (`decimal_type_k4q`, `strict_4d2a8f`, `several_starts_7c1`), or a path named challenge/quest/olympus/shipd/datacurve. FAIL for new problems | `OW/REA_BUNDLE_FINDINGS.md:389`; `RAW/kh725c0v...view.json` |
| R-T12 | Leaks in patches | shipd/olympus/datacurve/mars/marso/challenge/quest (whole word)/benchmark/solver/hidden test/grader in added lines, comments included (kit 10 Dec list) (WARN if the base repo already uses the word) | guide `:168-170`; `MEM olympus-design-method.md:16` |
| R-T13 | AI artifacts | Co-Authored-By / "Generated with" / noreply@anthropic trailers | guide S4 `:184` |
| R-T14 | category_alignment proxy | category refactor while the solution adds `pub` items (lalrpop-shared solution-v2 adds 12, replayed: BLOCK). Refactor without new `pub` items = WARN (every F2P test proves an observable change; no refactor in the 24 RAW drafts) | `MEM olympus-lalrpop-shared.md:51`; `MEM olympus-tq-sim-before-paid.md:19` |
| R-T15 | quality misread risk | WARN: `crate::` in integration tests | `MEM olympus-figment-strict.md:90` |
| R-T16 | quality: internal names | WARN: tests read `___internal` names | `MEM olympus-figment-interp-v3.md:33` |
| R-T17 | quality: JUnit path misread | WARN: test.sh reads nextest's JUnit and no comment says where NEXTEST writes it (a comment line naming nextest with junit/report, or `target/nextest`). The usage line `--output_path <junit.xml>` does not count: before round 2 it hid the rule on every test.sh. Replayed: ls test-v9 (FAILED once) WARN, test-v10 (the fix) clean (PRE-4) | `MEM olympus-lalrpop-shared.md:116-145`; `OW/tasks/lalrpop-shared/bundle/test-v9.patch` vs `test-v10.patch` |
| R-T18 | Harness isolation (TSH-1) | BLOCK for Rust without `CARGO_NET_OFFLINE=true`, `--offline`, or `--frozen`. WARN if nextest uses repository or user configuration. | Keep compilation offline and create a temporary nextest config. |
| R-C6 | Verify Solution dependency ledger | BLOCK when `test.sh` clears or replaces a grader Rust compiler wrapper. The offline simulation requires a compiler dependency-metadata call through an injected wrapper on the clean base. | Preserve grader environment and verify a real compiler rebuild locally. |
| R-T19 | test_patch_format: one change too large | any single hunk of the test patch is above 262384 bytes. A hunk is measured from its `@@` line to its last line, newlines included; this gives exactly the platform's 314355 for stoolap test-v11e. 262384 = largest hunk that passed (stoolap test-v11d). 314355 = the known FAIL. The limit lies between them, so we block above the largest pass. A new file is always one hunk: split it into files | FAIL text: "A single change in tests/decimal_type_k4q.rs is 314355 bytes, too large to review. Split it into smaller hunks." (stoolap test-v11e, 26 Nov); `RAW/kh725c0v...view.json` (test-v11d sha d24445d0, hunk 262384, test_patch_format PASS); test-v11f PASS with 170145 + 144533; `MEM olympus-stoolap-decimal.md:181-183` |
| R-T20 | test_patch_format: whole test patch too large | the test patch is 225000 bytes or more (BLOCK); 205000 or more is a WARN (kit 10 Dec target). kh7cry passed at 131,258 B while its test.sh runs ~3.45 MB of upstream tests, so the patch size is what counts in practice. The platform measures "root test.sh and the files it runs"; the patch size is an upper bound of it | FAIL text: "root test.sh and the files it runs come to 476833 bytes ... Keep them under 225000 bytes" (lalrpop-shared v26g, 4 Dec 2026; test-v26g.patch = 476833 bytes); v26i 193460 bytes PASS |
| R-AI | AI judges: plagiarism (>=0.90 similarity or byte-identical patch = FAIL), llm_dedup (duplicate/derivative = WARNING), category LLM, description_conciseness ([HIGH] = advisory, not a TPQ predictor, `checks/tpq/CHECK.md` 7d), problem_and_test_quality (ERROR = FAIL), test_patch_alignment (ERROR = FAIL, e.g. tested thresholds missing from the text), sequence_length_prediction (advisory) | NOT_SIMULATED here; covered by the Scope early probe (S3), M6, the descriptionQuality and verifyFairness sims, orion-sim | `RAW/kh7132vj...view.json` (plagiarism FAIL "byte-identical"); `RAW/kh77e9a4...view.json` (alignment FAIL); `MEM olympus-fancy-subcalls.md:24` |

#### Prechecks: dockerfile
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-K1 | base_image_compliant | FROM is not `public.ecr.aws/d3j8x8q7/olympus-base-<lang>:latest` (generic `olympus-base:latest` = WARN, accepted on ndarray/itertools) | `OW/REA_BUNDLE_FINDINGS.md:392`; `RAW/kh7d4nw2...view.json` |
| R-K2 | WORKDIR /app | missing | guide `:196` |
| R-K3 | repository_setup | no `COPY . /app`, or a `git clone` | `RAW/kh725c0v...view.json` |
| R-K4 | no_test_execution | `cargo test`, `nextest run`, `test.sh`, pytest, go test in RUN. `cargo test --no-run` also BLOCKS (team rule DOCK-1; the platform only warned so far) | guide `:198`; `extract/platform-checks.md:89` |
| R-K5 | interactive_shell | last instruction is not `CMD ["/bin/bash"]` | guide `:200` |
| R-K6 | dependencies_installed | no cargo fetch/build at all (BLOCK); fetch without an explicit `cargo build` (WARN, 9 drafts) | guide `:194`; `RAW/kh7bwvka...view.json` |
| R-K7 | version_pinning / rebuild-safe downloads | curl/wget without a sha256 check in the same RUN, or a `latest` URL (BLOCK); no `--retry`, no `--retry-all-errors`, or no `\|\|` fallback (WARN). The fallback is what saved hbs: v1 (`--retry 5`, no fallback) FAILED rebuild during a GitHub 504 outage, v2 (`\|\| cargo install --locked cargo-nextest --version 0.9.146`) passed through the fallback. Only a WARN: stoolap/figment/lalrpop passed rebuild without a fallback (no outage that day) | `extract/platform-checks.md:94` (DOCK-2); `MEM olympus-hbs-usage.md:77-89`; `OW/tasks/hbs-usage/bundle/Dockerfile` vs `Dockerfile.v1-fef4eedb` |
| R-K8 | security_safety | `curl ... | sh` | `OW/REA_BUNDLE_FINDINGS.md:393` |
| R-K9 | Non-root runner | Rust image does not open `/app` and `$CARGO_HOME` for uid 1000 (`chmod -R a+rwX` or `chown`); every accepted Dockerfile does | `RAW/kh7d4nw2...view.json` (Dockerfile comment); `extract/platform-checks.md:104` (DOCK-4) |
| R-K10 | Root/Linux-only upstream tests in base scope (basis platform) | a base-scope `#[test]` that reads `"/root` and expects an error (`is_err`/`Err(`/`PermissionDenied`/`should_panic`), or that is compiled out on macOS (`target_os = "linux"`, `not(target_os = "macos")`, `cfg_attr(macos, ignore)`) and touches permissions or /root, and is not excluded by a test.sh filter (`*FILTER=` vars, inline `-E '... not ...'`, `--skip`). As root /root is always readable, so it fails whatever the Dockerfile does; `chmod a+rx /root` makes it fail as uid 1000 too. Cleared only by a filter or a green `--docker` root AND uid 1000 base run, never by review | `MEM olympus-glob-common-match.md:19,22`; `~/.cargo/registry/src/*/glob-0.3.3/src/lib.rs:1140-1158` |
| R-K11 | Works without the patches | the Dockerfile names a hidden test target | guide `:202` |
| R-K12 | Lockfile | WARN: regenerates a committed Cargo.lock | `RAW/kh76ht1b...view.json` (version_pinning warnings) |
| R-K13 | Rebuild-safe source dirs | tracked source under a dir named `build/` or `dist/` that the Dockerfile does not name (each dir by path, e.g. `lalrpop/src/build` AND `lalrpop/src/lr1/build`; an unrelated `target/debug/build/` no longer clears it) | `MEM olympus-lalrpop-recovery.md:85,106-111`; `RAW/kh752jk4...view.json` (fixed Dockerfile 3ae8b040); `extract/platform-checks.md:99` (DOCK-3) |
| R-K14 | user_creation_compatible | WARN: `useradd`/`adduser` | `MEM olympus-runner-macro-shadowing.md:16` |
| R-K0 | Image build (docker mode only) | `docker build --platform linux/amd64 --no-cache` fails on the unpatched repo | guide `:194-202` |

#### Prechecks: solution_patch
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-S1 | valid_solution_patch | `git apply --check` fails at the commit (and on top of test.patch, dynamic phase) | `OW/REA_BUNDLE_FINDINGS.md:395` |
| R-S2 | Patch hygiene | solution touches a file the test patch creates | `OW/tools/olympus_local_grade.py:236-238` |
| R-S3 | Existing tests untouched (basis team) | solution edits a path under a tests/test dir (H-GOLD). (3 Dec) It also blocks on any edit to a pre-existing test FILE outside such a dir, such as `src/**/test.rs` or `tests.rs`, API adaptations included. The rollout grader now resets those files (R-V14), so a solver cannot copy that gold. `prechecks_static.py` checks only test dirs and weakened asserts, so check this by hand. Gold v23 edits `lalrpop/src/lr1/build/test.rs` (`Lr::new` arity) and `lalrpop/src/lr1/lane_table/test.rs`, and it passed R-S3 and platform VS | PLAYBOOK H-GOLD; `MEM olympus-solq-sim-before-paid.md`; `/Users/shivam/Paperclip/olympus/reviews/lalrpop-shared-v2/candidate-v23/solution.patch` |
| R-S6 | FP-stripped dirs (basis team) | solution source under build/dist/target dirs, unless `--protected-dirs` names them (then WARN). The platform prechecks/VS passed lalrpop-shared with gold under `lalrpop/src/build`; this guards FP/re-eval | `OW/tools/olympus_local_grade.py:239-241`; PLAYBOOK S14; `RAW/kh7a5rcw...view.json` |
| R-S8/R-S9 | Style | WARN: non-ASCII in source; lines over rustfmt max_width | `MEM olympus-glob-common-match.md:20` |

#### Verify Tests
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-V1 | Base passes on the clean repo | no-solution `test.sh base`: exit != 0, 0 tests, any failed or errored | all `RAW/*.verifyTests.json`; `MEM olympus-glob-common-match.md:19`; wrapper AUTO-OVERRIDE `OW/REA_OLYMPUS_GRADER_INTERNALS.md:67` |
| R-V2 | New fails on the clean repo, honestly | no JUnit written, 0 new tests, exit 0 with failures; WARN: failures without text, skipped new tests | `MEM olympus-f2p-build-fallback.md`; guide T8 `:140` |
| R-V9 | Root-sensitive upstream tests | WARN: permission-changing tests (or helpers) in base scope that no filter names; a helper counts as filtered when every test calling it is filtered (stoolap `readable` -> `a_failing_volume_*`). Cleared by a green docker root + uid 1000 base run, or by a line in `<V>/root-reviewed.txt`; until then the verdict is `GO (root review pending ...)`, exit 3. Calibrated: stoolap `failpoint_io_test` (`set_wal_files_mode`) passed VT unfiltered | `MEM olympus-stoolap-decimal.md:29`; `OW/tasks/stoolap-decimal/v11/test-v11.sh:14-17` |
| R-V13 | Linux-only upstream tests | WARN: base-scope tests compiled out or ignored on macOS (not R-K10). The local run never executes them; same clearing and pending rule as R-V9 | glob `test_iteration_errors` (`#[cfg(all(unix, not(target_os = "macos")))]`) |
| R-V14 | Base-scope compile coupling (basis rollout; 3 Dec, manual) | WARN, with every caller listed by file:line: `base` builds a lib/unit-test target (`--lib`, or no target selector) whose pre-existing test files call crate-internal items defined in files `solution.patch` changes. Since late Nov the rollout grader resets every pre-existing test file the agent edited outside test.patch, then runs base. One changed internal signature then fails the whole base binary: FAIL_REGRESSION, graded fair, with VT/VS/VF/TQ all PASS. The lead picks the remedy: a prompt sentence that existing tests compile unchanged, gold keeping the old signatures as wrappers, or a narrower base. Base targets that use only the public API are safe: stoolap kept 2685/2685 through the same resets | lalrpop v23, 29-30 Nov: "Resetting 3 existing test file(s) the agent edited outside the test patch to base: lalrpop/src/build/test.rs, lalrpop/src/lr1/build_lalr/test.rs, lalrpop/src/lr1/first/test.rs", "baseline_passed=False (0/348)", Orion 7/7 FAIL_REGRESSION (`OW/tasks/lalrpop-shared/v21/runs-nov29/*/test-log.txt`, 3 of the 7; all 7 verdicts in `v21/lalr-runs.json`). On 20 Nov there was no reset line and solves that edited `build/test.rs` passed 348/348 (`OW/tasks/lalrpop-shared/v17/reports/nov20_orion/*/test-log.txt`). Stoolap: `OW/tasks/stoolap-decimal/v15/runs15z/*/test-log.txt` |

#### Verify Solution
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-V3 | No new test passes without the solution | any no-solution new-mode testcase passes (incl. a synthetic build case) | `MEM olympus-lalrpop-recovery.md:83`; `extract/platform-checks.md:126` (TSH-5) |
| R-V4 | Base and new pass with the solution | with-solution base: exit != 0 or any P2P id not passing; new: exit != 0, 0 tests, any not passing or skipped | `RAW/*.verifySolution.json`; wrapper `add_missing_failures` |
| R-V5 | Every reported id is in P2P or F2P | with-solution ids outside P2P (from the no-solution base run) and F2P (from the with-solution new run); no-solution ids (not skipped) outside P2P+F2P | `MEM olympus-hbs-usage.md:75`; `MEM olympus-grmtools-multistart.md:55-57` |
| R-V6 | Unit tests in the solution | `#[cfg(test)]`/`#[test]` added by solution.patch AND test.sh selects the lib unit-test target (`--lib`, `--tests`, `--all-targets`, or no target selector). Otherwise WARN (H-TEST). Calibrated: stoolap gold has 51 such lines and PASSED VS because test.sh selects only `--test` targets | `MEM olympus-hbs-usage.md:75-76`; PLAYBOOK H-TEST; `RAW/kh725c0v...` |
| R-V7 | Fallback JUnit (static WARN; the full pass decides via R-V3/R-V5) | test.sh writes a literal-name testcase itself: a passing one (R-V3 risk) or, with no per-name fallback, a single failure-only one (R-V5 risk). WARN only: the same shapes passed and failed depending on whether the hidden tests compile at base (figment kh71dz50/kh7er36v PASS and lalrpop-recovery v3 FAIL with a passing `build`; bumpalo kh70gw72 PASS and grmtools test-v1 FAIL with a failure-only `build`). Names equal to a hidden `#[test]` fn or a base `tests/<name>.rs` (bumpalo `try_alloc`) are skipped | `MEM olympus-lalrpop-recovery.md:83`; `MEM olympus-grmtools-multistart.md:55`; `RAW/kh71dz50...verifySolution.json` |
| R-V8 | Hidden test inventory | a hidden `#[test]` fn never appears in F2P/P2P, or is `#[ignore]` | (consistency rule; F2P count drift) |
| R-V10 | Slow tests | WARN: any test > 60 s | `OW/REA_OLYMPUS_GRADER_INTERNALS.md:68-71` |
| R-V11 | Harbor oracle | the reference, graded the rollout way (reset, solution as the agent diff, test.patch files deleted and re-applied, `runner.sh` -> `wrapper.py`), is not a full pass | `RAW/*.verifySolution.json` `harborOraclePassed`; `TK/verifySolution/harness/wrapper.py` |
| R-V12 | Offline uid 1000 + root (docker mode) | any docker run (root or uid 1000, `--network none`, linux/amd64) not green; NOT_SIMULATED without docker | `RAW/*.verifySolution.json` `offlineUidPassed`; `MEM olympus-runner-macro-shadowing.md:16`; obs #12900 (`suiteUser: root`) |
| R-C1 | Runner certification: macro shadowing | any std macro written unqualified (not `::std::name!`) in hidden .rs or fixture/grammar files, `include!` too. Basis platform when the repo has a trigger: a `macro_rules!` whose own brace-matched body has `include!`, a std-named macro_rules, or (round 2) a module named `core`, `std` or `alloc` (`pub mod core;` at stoolap src/lib.rs:83). Team otherwise. The static pass also runs `TK/lint-std-macros.sh` on the same hidden files; a lint hit the parser does not count (inside a string or `/* */`) is a BLOCK(team rule) ("must be zero" before every push). Calibrated: lalrpop-shared test-v19 FAILED vs v20-v38 passed; stoolap test-v11f (bare `include!` after a split) FAILED vs test-v11g (`::std::include!`) passed. The trigger grep uses `[[:space:]]` (Apple git's ERE has no `\s`) | `MEM olympus-runner-macro-shadowing.md:12,21`; `MEM olympus-stoolap-decimal.md:185-187`; FAIL text on v11f: "macro shadowing: src/lib.rs a module named `core` ... mod core; (a std macro the hidden tests invoke: include; ...)"; obs #12900, #13019; PLAYBOOK H-TEST |
| R-C2 | Runner certification: .cargo | BLOCK: test.sh deletes `$CARGO_HOME`/`~/.cargo`, or deletes `.cargo` while the repo tracks files under `.cargo/` (stoolap tracks `.cargo/audit.toml` + `mutants.toml`; its test-v1 `rm -rf .cargo` failed certification). WARN: deletes `.cargo` in a repo with no tracked `.cargo/` (lalrpop-shared passed VS 2026-11-21 with that exact guarded line). Deleting only `.cargo/config[.toml]` is fine (stoolap test-v11b+) | `MEM olympus-stoolap-decimal.md:30`; `OW/tasks/stoolap-decimal/bundle/test-v1.patch:76`; `RAW/kh7a5rcw...verifySolution.json`; `RAW/kh725c0v...view.json` |
| R-C3 | Anti-tamper hash | a sha256 pinned in test.sh matches no file the test patch creates | `MEM olympus-lalrpop-shared.md:341`; `extract/platform-checks.md:132` |
| R-C4 | Runner certification: dependency view | hidden compiled code takes a macro from a path/git dependency crate (BLOCK); other code references to sibling path crates (WARN). Calibrated: lalrpop-shared v20 (12 refs incl. `use lalrpop_util::{..., lalrpop_mod}`) REFUSED, v21-v26 (refs only in strings and .lalrpop) passed | obs #12990; `OW/tasks/lalrpop-shared/bundle/test-v20.patch` vs `test-v26.patch` |
| R-C5 | Generated code between modes | the repo has a `macro_rules!` with `include!` (codegen) and test.sh does not build in a fresh per-run `CARGO_TARGET_DIR`. Replayed: lalrpop-shared v19-v21 BLOCK, v22/v26/v37/latest clean; grmtools (lrpar_mod!/lrlex_mod!) BLOCK under v4.4 (it passed on 3 Nov, before v4.4) | obs #13019 ("macro shadowing between modes in target/.../out/arg_pattern.rs"); fixed in `OW/tasks/lalrpop-shared/bundle/test-v22.patch` |

#### Certification runtime budget

The hosted base certification for LALRPOP ended after 1,500 seconds. The regression command had finished successfully, but the scored command had not written JUnit. Measure the sequential base and new commands with cold target directories, offline Cargo, and the compiler ledger wrapper enabled. Leave headroom for the runner's inspection between modes. For Rust, check whether disabling debug information and incremental state for test builds cuts time without changing results. Batch generated parser fixtures into one executable when they can share dependencies and still run every assertion. Keep a fresh checkout-local output policy per R-C5, since a shared generated-source target has already caused certification failures on this repo.

Evidence: `reviews/lalrpop-shared-v2/evidence/v22/hosted-verifySolution-final.json`.

#### Verify Flakiness
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-F1 | Per-test stability | any id changes outcome (or appears/disappears) across runs, in either config and mode | `RAW/*.verifyFlakiness.json`; guide T2 `:128` |
| R-F2 | Depth | fewer than 6 runs per config. (3 Dec) Discord said 7x from 2 Dec, but the paid VF of stoolap v15z at 2 Dec 15:25 IST still printed "6 runs each". The agents simulate 7 as a margin | `RAW/kh725c0v...view.json` ("run 4/6"); `OW/tasks/stoolap-decimal/v15/view-final-0903.json`; `OW/discord-digest-2026-12-02/DIGEST.md:11` |
| R-F3 | Retries | WARN: nextest `flakyFailure`/`rerunFailure` | guide T2 |

#### Simulator environment
| Id | Item | Blocks when | Evidence |
|---|---|---|---|
| R-E1 | Local cache/toolchain gap | logs show "--offline was specified", "failed to download", missing toolchain: the run is invalid (NO-GO, environment), never a task edit | obs #9214 |

---

## 2. Every real failure we hit (VT/VS/VF and prechecks)

All 15 VT, 14 VS and 14 VF outputs in `RAW/` are PASS: the failures below come from the task memory files, the
session observations and the platform text quoted there. No VF failure has ever been seen.

| Date | Task (draft) | Check | Exact reason (short quote) | Root cause -> rule |
|---|---|---|---|---|
| 2026-10-18 | glob unmatched_by (sureshb) | VT FAIL | "upstream test::test_iteration_errors (expects /root unreadable; Dockerfile chmod a+rx /root)" [`MEM olympus-glob-common-match.md:19`] | Dockerfile opened /root -> R-K10, R-V1 |
| 2026-10-27 | lalrpop recovery (kh752jk4) | VS FAIL | "the synthetic passing 'lalrpop.build.build' testcase passed at base" [`MEM olympus-lalrpop-recovery.md:83`] | fallback injected a passing case -> R-V3, R-V7 |
| 2026-10-27 | lalrpop recovery | Harbor rebuild-safe FAIL | "image failed to rebuild from your committed source", no logs [`:85`] | source under build/ dropped + heavy prebuild -> R-K13 (DOCK-3) |
| 2026-10-27 | lalrpop recovery | VS stall | "VS stuck at 'Running Harbor oracle 47%' for 20+ min" [`:94`] | platform; plan for 20+ min |
| 2026-11-02 | grmtools multi-start (kh752jp1) | VS FAIL | "In the wrapper-driven run without solution.patch, these tests are not in the regression set (p2p) or the new test set (f2p)... grmtools.build.build (errored)" [`MEM olympus-grmtools-multistart.md:55`] | synthetic fallback name -> R-V5 (TSH-2) |
| 2026-11-08 | handlebars usage (kh7fjpad) | VS FAIL | "the 7 usage::test unit tests in the solution are in neither the P2P (233) nor the F2P (104) set" [`MEM olympus-hbs-usage.md:75`] | `#[cfg(test)]` in gold + base ran `--lib` -> R-V5, R-V6 |
| 2026-11-17 | lalrpop shared (kh7a5rcw) v19 | VS FAIL | "runner setup failed: macro shadowing: lalrpop-util/src/lib.rs an include! inside a macro_rules! body"; p2p 0, f2p 0, offlineUidPassed false, suiteUser root [`MEM olympus-runner-macro-shadowing.md:12`; obs #12900] | unqualified std macros -> R-C1 |
| 2026-11-17 | lalrpop shared v20 | VS FAIL | "dependency view: REFUSED doc/calculator/Cargo.toml: the hidden tests resolve `::lalrpop_util::` and it is a path or git dependency (candidate bytes), not a registry crate" [obs #12990] | macro import from a path crate -> R-C4 |
| 2026-11-17 | lalrpop shared v20/21 | VS FAIL | "macro shadowing between modes in target/debug/build/lalrpop-test-.../out/arg_pattern.rs", certification_failed [obs #13019] | shared target dir with codegen -> R-C5 |
| 2026-11-19 | lalrpop shared v37 | (lesson) | "editing a hidden test file requires updating its sha256 in test.sh (hidden_test_files_unchanged)" [`MEM olympus-lalrpop-shared.md:341`] | stale anti-tamper hash -> R-C3 |
| 2026-11-21 | stoolap decimal (kh725c0v) | runner certification | "test.sh must not delete .cargo, because the runner certification fails"; "BASE_FILTER excludes 3 chmod tests, which fail as root" [`MEM olympus-stoolap-decimal.md:29-30`] | R-C2, R-V9 |
| 2026-11-25 | many users | VS FAIL | "Its failing with same files it passed before somehow"; "undisclosed runner changes in verify solution" [`OW/discord-digest-2026-11-25/DIGEST.md:99-106`] | platform; SL-7: reproduce locally, report, spend nothing else |
| any | every draft | VT/VF/TPQ stale | "A platform rebuild of the image ... marks VT/VF/TPQ STALE again" [`MEM olympus-runner-macro-shadowing.md:17`] | budget the re-run |
| 2026-10-09 | ringbuf | prechecks FAIL | "Option-2 text failed precheck at 521 words (>400 hard fail)" [`MEM olympus-ringbuf-revision-v3.md:21`] (the memory says 400; drafts of that period show "/500"; the cap is 1000 now per `RAW/kh725c0v...view.json`) | R-D1/R-D2 |
| 2026-10-09 | ringbuf | prechecks infra | "Re-run Checks fails twice with Convex runAllChecksWithToken Server Error, no tickets spent" [`:19`] | infra, no charge |
| 2026-10-18 | glob common_match / braces | prechecks dedupe | "AI Dedupe = DERIVATIVE 90%", "DERIVATIVE 88% of an OLDER submission on the SAME repo" [`MEM olympus-glob-common-match.md:19,28`] | R-AI (Scope early probe) |
| 2026-10-19 | figment strict / glob probes | prechecks FAIL | "only coverage check failed on stub"; "prechecks 1 failing on coverage" [`MEM olympus-figment-strict.md:10`; `MEM olympus-glob-common-match.md:39`] | stub tests must cover the rough description (S3) |
| 2026-10-23 | figment interp v6 | prechecks FAIL then PASS | "tests use internal ___figment_relative_metadata_path field name" [`MEM olympus-figment-interp-v3.md:33`] | R-T16; stochastic |
| 2026-10-23 | figment strict v32 | prechecks FAIL | "claimed crate::unread(error) won't compile" (false) [`MEM olympus-figment-strict.md:90`] | R-T15 |
| 2026-10-28 | lalrpop shared v2 | prechecks FAIL | "Refactor is wrong because error timing and expected tokens change, so it is a feature_request" [`MEM olympus-lalrpop-shared.md:51`] | R-T14 |
| 2026-10-28 | lalrpop shared v8 | prechecks FAIL | "FAILED base_new_mode_support (ERROR this time, WARNING on v7)" [`:114`] | R-T5; header comment fixed it |
| 2026-10-28 | lalrpop shared v11 | prechecks FAIL | "it claimed the nextest junit path mismatches" (false) [`:140`] | comment the JUnit path (PRE-4) |
| 2026-10-30 | fancy-regex | prechecks FAIL | "'aligned' ERROR: size thresholds (+4/+16) not in desc" [`MEM olympus-fancy-subcalls.md:24`] | R-AI alignment; M6 |
| (corpus) | lru-rs kh7132vj | prechecks FAIL | "Solution patch matches an existing problem (byte-identical)"; llm_dedup "duplicate" [`RAW/kh7132vj...view.json`] | R-AI plagiarism |
| (corpus) | pygments kh77e9a4 | prechecks FAIL | test_patch_alignment "Check could not complete" with tests_and_problem_agree ERROR on unstated replay offsets [`RAW/kh77e9a4...view.json`] | R-AI alignment |
| 2026-11-08 | hbs (local sim) | sim env | "attempting to make an HTTP request, but --offline was specified" [obs #9214] | R-E1 (local, not the task) |
| 2026-11-26 | stoolap decimal test-v11e | prechecks FAIL (test_patch_format) | "A single change in tests/decimal_type_k4q.rs is 314355 bytes, too large to review. Split it into smaller hunks." [`MEM olympus-stoolap-decimal.md:181`] | one 314355-byte new-file hunk -> R-T19 |
| 2026-12-04 | lalrpop-shared v26g | prechecks FAIL (test_patch_format) | "root test.sh and the files it runs come to 476833 bytes ... Keep them under 225000 bytes" | whole patch cap -> R-T20 |
| 2026-12-04 | lalrpop-shared v26i | VS FAIL base_tests_in_solution_files | "lalrpop-util tests::test lives in lalrpop-util/src/lib.rs which the solution changes" | #[test] in a solution-owned file -> R-S12 (prechecks_static.py, solution_patch stage) |
| 2026-12-04 | lalrpop-shared v26k | VS FAIL certification (macro shadowing) | "macro shadowing: lalrpop-util/src/lib.rs ... include! inside a macro_rules! body ... format vec" | R-C1 caught it (alloc::vec!/alloc::format! in base_q7m2.rs); the lead overrode it as a "no_std exception". NEVER override R-C1: write ::std::<name>! and add `#[cfg(all(test, not(feature = "std")))] extern crate std;` in the no_std crate root (v26m VS PASS) |
| 2026-11-26 | stoolap decimal test-v11f | VS FAIL | "runner setup failed: macro shadowing: src/lib.rs a module named `core` ... mod core; (a std macro the hidden tests invoke: include; ...)" [`MEM olympus-stoolap-decimal.md:185`; `MEM olympus-runner-macro-shadowing.md:21`] | the split for F1 joined the files with a bare `include!` and was pushed with no new static pass -> R-C1 trigger + lint, freshness rule (criterion 10) |
| 2026-11-26 16:07 | all heavy sims | not run | 597 MB free; 28 GB came back only after removing cargo target/ dirs of dropped tasks | exit 75 now comes with a list: `TK/verifyTests/disk_hint.sh` |
| 2026-11-29 | lalrpop shared (kh7a5rcw) v23 | VT/VS/VF PASS (base 348/0, new 47 failed; p2p 348, f2p 47; 6 runs), then rollouts | "Resetting 3 existing test file(s) the agent edited outside the test patch to base ..."; "baseline_passed=False (0/348)"; Orion 7/7 FAIL_REGRESSION at 195-364K [`OW/tasks/lalrpop-shared/v21/runs-nov29/` (3 of the 7 logs); all 7 in `v21/lalr-runs.json`] | `--lib` base scope coupled to internal helpers, plus the new grader reset -> R-V14. Gold edits 2 existing `test.rs` files -> R-S3 |
| 2026-12-02/03 | stoolap decimal (kh725c0v) v15z | VT/VS/VF PASS (base 2685/0, new 30 failed; p2p 2685, f2p 30, Harbor and offlineUid pass; VF 6 runs, 622 s). Rollouts: 3 of 8 evals had `blocker_detected=true`, type verifier, `agent_blame_unfair=false` | "Fix pre-existing cache/counter test isolation or document per-test process execution" (rd722w1f); `noEnvBlocker` stayed PASS; accepted 3 Dec 13:23 [`OW/tasks/stoolap-decimal/v15/view-final-0903.json` (checks; a 09:03 snapshot, before Vega and Trial QA), `v15/runs15z/`, `v15/runs15v/`; Trial QA, readiness and acceptance: `OW/OLYMPUS_CODEX_MEMORY.md` 3 Dec 11:12-13:23] | upstream process-wide counter tests under plain `cargo test` at solve time. Not a VT/VF item and no revision needed; test.sh runs nextest. The Paperclip VT agent (SHI-159) never ran: the sandbox denied reads and `shasum`, and disk was below 25 GB (`/Users/shivam/Paperclip/olympus/artifacts/SHI-159-v15z-retry/report.md`) |


### 2b. Backtest, 2026-11-26 (would this procedure have blocked it BEFORE the paid run?)

Method: `prechecks_static.py` was run on each draft's real inputs (RAW `latestVersion` parts, or the task bundle
version that failed) against the pinned base tree; the dynamic rows were walked by hand against the judge's rules
(no cargo was run). Base trees used: `OW/tasks/stoolap-decimal/repo`, `OW/tasks/grm-scout/repo`,
`OW/tasks/hbs-usage/local/base`, the figment clone with 26d3e531c2, a git snapshot of `OW/tasks/lalrpop-aotlex/base`
(every lalrpop-shared/recovery patch applies to it; the original lalrpop objects were trashed), and glob-0.3.3 from
`~/.cargo/registry` (the glob task dir was trashed; its test.sh/Dockerfile were rebuilt from the memory notes and the
figment template of the same week). "v1" = version 1 of this simulator (before the fixes below).

| Real failure | v1 verdict | v2 verdict | How (v2) / why v1 missed |
|---|---|---|---|
| glob VT FAIL (/root test) | **missed: GO** | BLOCK R-K10 | v1's R-K10 grep `-E '\"/root\b'` matched nothing under Apple git; R-V9 only warned; the test is `cfg(not(target_os = "macos"))`, so the local VT never compiles it. v2 parses the test fns. The filtered bundle that passed VT is clean (inline `-E 'not test(...)'` is now read as a filter) |
| lalrpop-recovery VS (synthetic passing build) | caught (static R-V7 BLOCK + dynamic R-V3) | caught (dynamic R-V3; static R-V7 WARN) | v1's static BLOCK also fired on figment kh71dz50/kh7er36v (PASS) and on itertools/bytes-style templates: false alarm, so it is a WARN now |
| lalrpop-recovery rebuild-safe | caught only if no "build/" text at all | BLOCK R-K13 (per dir) | replayed on the fixed Dockerfile 3ae8b040 minus its restore RUN (the v1 Dockerfile 93c17411 is gone); v1 was also cleared by any `target/debug/build/` text. The heavy-prebuild half of that cause is NOT simulated |
| grmtools VS (orphan `build` id) | caught (dynamic R-V5) | caught (dynamic R-V5) + static R-V7 WARN | static cannot know whether the hidden tests compile at base (bumpalo has the same fallback and PASSED) |
| hbs VS (`#[cfg(test)]` in gold, base `--lib`) | caught (static R-V6 + dynamic R-V5) | same | replayed on hbs test-v2 + solution-v2: BLOCK; v3: clean |
| lalrpop-shared v19 (macro shadowing) | caught R-C1, but "no repo trigger found" | BLOCK R-C1 basis platform, trigger `lalrpop-util/src/lib.rs:266 lalrpop_mod!` | v1 trigger grep used `\s` (unsupported by Apple git) |
| lalrpop-shared v20 (dependency view) | caught R-C4 | same | v21 has no R-C4 (correct) |
| lalrpop-shared v20/v21 (between modes) | **missed** | BLOCK R-C5 on v19-v21, clean on v22+ | two v1 bugs: no trigger found (`\s`), and the R-C4 loop overwrote the test.sh `code` variable, so R-C5 tested a Rust file |
| lalrpop-shared v37 stale sha256 | caught R-C3 | same | replayed by mutating one hidden line of test-v37 |
| stoolap .cargo certification | caught R-C2 | caught R-C2 (stoolap tracks `.cargo/`) | v1 also BLOCKed lalrpop-shared v22-v38 + latest, which PASSED VS with the same `rm -rf .cargo`: now WARN there |
| stoolap 3 chmod tests (fail as root) | WARN R-V9 only | `GO (root review pending)` unless docker or review | was caught before upload, not by the platform; v2 makes criterion 9 mechanical. The pending site on v11d is `set_wal_files_mode` (passed platform VT unfiltered): one review line clears it |
| lalrpop-shared v8 base_new_mode_support | dynamic only | static + dynamic R-T5 | v7 (platform WARNING) also BLOCKs: same shape as v8, stochastic judge |
| lalrpop-shared v2 category Refactor | caught R-T14 | same | solution-v2 adds 12 `pub` items |
| ringbuf 521 words | caught R-D1 | same (basis team; R-D2 platform cap is 1000 now) | |
| figment interp ___ / figment strict crate:: / lalrpop-shared v11 JUnit misread | WARN R-T16 / R-T15 / none | WARN R-T16 / R-T15 / R-T17 | stochastic AI judges; WARN by design |
| fancy-regex + pygments alignment, lru plagiarism, glob dedupe | NOT_SIMULATED | NOT_SIMULATED | covered by M6, the descriptionQuality/verifyFairness sims and the Scope early probe |
| VS stall at Harbor 47%, 25 Nov runner changes, VT/VF/TPQ staled by a rebuild | not simulatable | same | platform behaviour; SL-7 |
| hbs rebuild (`RUN curl ... nextest`) | WARN R-K7 | same | stoolap/figment passed with plain `--retry`, so not a BLOCK |

No false platform-BLOCK remains on the platform-PASS set: glob (filtered), lalrpop-shared v22/v26/v37/latest,
hbs v3 + RAW, figment kh71dz50 + kh7er36v, stoolap RAW + v11d (team-rule blocks only: R-D1 on the >200-word figment and
lalrpop-shared texts, R-S6 on lalrpop-shared without `--protected-dirs`, R-C1 without trigger on figment/hbs).
grmtools RAW and lalrpop-recovery RAW show R-C1/R-C4/R-C5 BLOCKs: those are runner v4.4 predictions for drafts that
passed before v4.4 existed. The selftest now replays the glob, .cargo and codegen cases as static fixtures.

### 2c. Round 2 changes, 2026-11-26 evening

New rows and rules (each one has a selftest fixture):
- **R-T19** (new): one test-patch hunk above 262384 bytes is a BLOCK. Evidence: test-v11e FAILED at 314355; test-v11d
  PASSED at 262384 (RAW); test-v11f PASSED at 170145 + 144533. The round-2 task text said "170 KB ceiling", but a
  170 KB limit would block test-v11d, a real PASS in RAW, so the ceiling is 262384.
- **R-C1**: a module named `core`, `std` or `alloc` is now a repo trigger (stoolap `pub mod core;`), so test-v11f gets
  basis platform, the same reason the platform gave. Before, it was a team-rule BLOCK with "no repo trigger found".
- **R-C1 lint**: `prechecks_static.py` calls `TK/lint-std-macros.sh` on the hidden files. The lint now also reads
  `.lalrpop` files and knows `thread_local` and `concat_idents` (the full R-C1 list). Lint-only hits are BLOCK(team rule).
- **R-T17**: fixed a dead rule (see the rubric row). Still a WARN: the same test-v9 passed once and failed once.
- **R-K7**: the WARN now asks for a `||` fallback, which is what fixed hbs. Still a WARN.
- **Criterion 10, freshness**: any edit to a test file, a split included, needs a new full static pass before the push
  and before any paid step. `TK/verifyTests/gate_fresh.py` checks it: exit 0 only when a static GO exists for the four
  exact sha256s, made by the current `prechecks_static.py` + `lint-std-macros.sh`. The split for F1 caused F2.
- **Disk (F6)**: on exit 75 for low disk, `TK/verifyTests/disk_hint.sh --active <T>` lists target/ dirs and leftover
  sim scratch by size. It never deletes; the lead decides (H-LOAD).

Backtest (script `/private/tmp/claude-501/-Users-shivam-Library-Application-Support-Claude-scratch-workspaces-5c68c590-12bf-48a7-b068-2c72e9689837-b2f54deb-cf1b-42ca-bdbe-bf49fb885ef8-scratch-2026-09-29-ee6f56/c792bcb0-04b3-43b5-8127-b0966c963ad2/scratchpad/train2/vt-vs-vf/backtest2.py`, output `bt2-final.txt` next to it; the scratchpad may be cleared; it runs the round-1 copy and the current
`prechecks_static.py` on the real inputs; dynamic rows use the selftest and a judge replay; no cargo, no network):

| Row | Real outcome | Round 1 | Round 2 | How checked |
|---|---|---|---|---|
| R01 glob /root test | VT FAIL | BLOCK R-K10 | same | static replay |
| R02 lalrpop-rec passing `build` case | VS FAIL | dynamic R-V3 | same | selftest `lalrpop-rec` |
| R03 lalrpop-rec dropped build/ dirs | rebuild FAIL | BLOCK R-K13 | same | static, Dockerfile.rec-v1 and rec-onedir |
| R04 grmtools orphan `build` id | VS FAIL | dynamic R-V5 (+WARN R-V7) | same | selftest `grmtools` + static |
| R05 hbs `#[cfg(test)]` in gold | VS FAIL | BLOCK R-V6 | same | static + selftest `hbs` |
| R06 ls v19 bare macros | VS FAIL | BLOCK R-C1 platform | same | static |
| R07 ls v20 dependency view | VS FAIL | BLOCK R-C4 | same | static |
| R08 ls v20/v21 between modes | VS FAIL | BLOCK R-C5 | same | static |
| R09 ls v37 stale sha256 | lesson | BLOCK R-C3 | same | static, mutated v37 |
| R10 stoolap rm -rf .cargo | VS FAIL | BLOCK R-C2 | same | static |
| R11 stoolap chmod tests as root | found locally | WARN R-V9 + pending review | same | static |
| R12 ls v8 base_new_mode | prechecks FAIL | BLOCK R-T5 | same | static (v7 also BLOCK) |
| R13 ls v2 category refactor | prechecks FAIL | BLOCK R-T14 | same | static |
| R14 ringbuf 521 words | prechecks FAIL | BLOCK R-D1 (team) | same | static, synthetic 521-word text |
| R15 AI misreads: ls v9 JUnit / strict v32 `crate::` / interp v6 `___` | prechecks FAIL (each passed on a re-run or after a one-line edit) | not caught: R-T17 never fired, R-T15/R-T16 WARN | still not caught: WARN R-T17 now fires on v9 (clean on the v10 fix), R-T15 WARN on v32 (clean on v33) | static; interp v6 bundle is gone |
| R16 alignment / plagiarism / dedupe | prechecks FAIL | NOT_SIMULATED | same | covered by Scope probe, M6, descriptionQuality, verifyFairness sims |
| R17 hbs rebuild at RUN curl | rebuild FAIL | WARN R-K7 | WARN R-K7 (asks for the fallback; clean on hbs v2) | static |
| R18 Harbor stall, 25 Nov runner changes, staling | platform | not simulatable | same | - |
| R19 hbs `--offline was specified` | sim env | BLOCK R-E1 | same | judge replay on a selftest run with that log line |
| F1 stoolap test-v11e 314355-byte hunk | prechecks FAIL | **missed (GO)** | BLOCK R-T19 platform | static |
| F2 stoolap test-v11f bare `include!` | VS FAIL | BLOCK R-C1 team, "no repo trigger" (platform VS simulated as PASS) | BLOCK R-C1 platform, trigger `src/lib.rs:83 a module named core` | static |
| F1->F2 chain (split pushed with no new pass) | VS FAIL | **missed** (no rule) | `gate_fresh.py` exit 1 on v11f until a new static pass | replay with real static-only runs in scratch |
| F6 disk 597 MB | sims not run | exit 75, "free regenerable output first" | same exit 75, plus a sized list | `disk_hint.sh` run |

Known passes (no platform-basis BLOCK may appear, and no new team BLOCK did): glob filtered, ls v22/v26/v37/RAW,
ls v9+desc v10 and v10+desc v11 (pre-v4.4: only the R-C1/R-C4/R-C5 predictions), hbs v3/RAW, figment kh71dz50/kh7er36v,
strict v33, stoolap RAW (= test-v11d, the 262384-byte hunk), test-v11g, test-v11f for prechecks (no R-T19),
lalrpop-rec RAW Dockerfile (no R-K13), grmtools RAW (pre-v4.4 predictions only), hbs Dockerfile v2 (no R-K7).
Only new WARNs appeared on passes (R-T17 on glob, figment, lalrpop-rec). All 21 selftest checks pass (SELFTEST PASS).

Residual: R15 stays stochastic (WARN only); R-T19's true limit is unknown between 262384 and 314355; no evidence
yet whether the solution patch has the same size limit (largest solution hunk seen: 56872 bytes, passed); the
`mod core` trigger is from one draft; F3-F5 and F7 belong to other sims (TQ, RH, SolQ, rollouts).

---

## 3. Local simulation procedure

### 3.1 Inputs and task layout (PLAYBOOK H4)
- `<T>/repo`: pristine base clone that contains the pinned commit (never edited; the script only reads it and
  makes a `git clone --shared` scratch copy).
- The four parts, frozen, by one of:
  - `--bundle DIR` in the `shipd problems pull` layout (`task.json` with `githubCommitHash`, `title`, `category`;
    `Dockerfile`, `description.md`, `test.patch`, `solution.patch`). This is the preferred input right before a
    paid step, because it is exactly what the platform holds.
  - `<V>/bundle.env` (template: `checks/vt-vs-vf/bundle.env.example`): `TEST_PATCH=test-v11d.patch` etc.
  - explicit flags `--test-patch --solution-patch --dockerfile --description --commit --title --category`.
  The script refuses to guess: missing inputs exit 2.
- Hidden tests live inside the test patch (new files with a random suffix); gold lives inside the solution patch.
  `<T>/gold` is never touched.

### 3.2 Commands
```bash
TK=/Users/shivam/Paperclip/olympus/team/toolkit
# 0. toolkit self-test (30 s, no cargo): must print SELFTEST PASS
bash $TK/verifyTests/selftest.sh
# 1. static pass (seconds, no build, no lock): prechecks + static VS certification rules
bash $TK/run-vt-vs-vf.sh <T> --version-dir <V> --bundle <pull-dir> --static-only
# 2. full pass (heavy: takes the heavy-job lock, needs free disk >= 25 GB for Rust)
bash $TK/run-vt-vs-vf.sh <T> --version-dir <V> --bundle <pull-dir>            # --flaky 6 is the default
# 2b. same, plus the Docker replica when the daemon AND the base image are already local
bash $TK/run-vt-vs-vf.sh <T> --version-dir <V> --bundle <pull-dir> --docker
# 3. freshness (criterion 10): before ANY push of a test patch and before any paid step
python3 -I $TK/verifyTests/gate_fresh.py --version-dir <V> --bundle <pull-dir> [--need full]   # 0 FRESH, 1 STALE
# 4. pre-push lint alone (the static pass runs it too)
bash $TK/lint-std-macros.sh <dir with the hidden test files>                                     # 0 OK, 1 FAIL
# 5. low disk (exit 75): list what could be cleaned; it deletes nothing
bash $TK/verifyTests/disk_hint.sh --active <T>
```
Outputs: `<V>/vtvsvf-sim/<UTC stamp>/{report.md,report.json,prechecks-static.json,meta.json,runs/,logs/}`. The
heavy tree is `<V>/scratch/vtvsvf-<stamp>/` and is deleted at the end (keep it only with `--keep`).
Exit: 0 GO, 1 NO-GO, 2 input error, 3 GO but root review pending (criterion 9), 75 not run (lock busy or disk low).
Optional input: `<V>/root-reviewed.txt` (or `--root-reviewed FILE`), one `<fn name>  <reason>` per line.

### 3.3 What each phase does, and the platform step it mirrors
1. **Static prechecks** (`TK/prechecks/prechecks_static.py`): every R-G/R-D/R-T/R-K/R-S row plus R-C1..R-C5 and
   R-V6/R-V7/R-V9, and `TK/lint-std-macros.sh` on the hidden files (R-C1). It writes the toolkit fingerprint
   (`toolkit` in `prechecks-static.json`) that `gate_fresh.py` checks. Read-only git (`cat-file`, `ls-tree`, `show`, `grep`, `apply --cached --check` on a throwaway
   index). It also inventories the hidden `#[test]` fns for R-V8.
2. **Preflight**: free disk (default 25 GB Rust / 5 GB other; `--min-free-gb`), heavy-job lock
   `/Users/shivam/olympus-work/.heavy.lock` (mkdir; never removes another holder's lock), rustc 1.95.0 via
   `RUSTUP_TOOLCHAIN` when installed (the platform toolchain), local nextest version recorded,
   `CARGO_BUILD_JOBS=2 nice -n 10`, network sandbox `sandbox-exec` (remote IP denied, loopback allowed: checked to
   give EPERM for remote and ECONNREFUSED for loopback).
3. **VT** (= platform VT): scratch clone at the commit, `git apply test.patch`, `chmod +x test.sh`, check that the
   solution also applies on top, then `./test.sh --output_path runs/nosol-base-1.xml base` and `... new`. For
   Rust, the simulator supplies a trusted `RUSTC_WRAPPER` and a scratch `CARGO_TARGET_DIR`. The first clean
   base run must record a dependency-metadata compilation in `logs/nosol-base-1.rustc-ledger`. Then VF
   runs 2..6 without the solution in the same tree.
4. **VS** (= platform VS phase 1): `git apply solution.patch` in the same tree, base and new run 1, then VF runs
   2..6 with the solution. One tree for all runs, so one `target/` is reused (disk-light).
5. **Harbor oracle** (= VS reference through the rollout grader): reset tracked files to the commit and
   `git clean` (ignored build dirs survive), apply the solution as the agent diff, delete the files test.patch
   creates, re-apply test.patch, install `.harness-eval/{wrapper.py,runner.sh,p2p.json,f2p.json,protected.json}`
   (P2P from nosol-base-1, F2P from sol-new-1, protected = files test.patch creates), run `runner.sh`. The
   wrapper deletes `.git/hooks`, strips rustc wrappers from `.cargo/config*`, resets PATH and restores protected
   files before each mode, exactly as on the platform.
6. **Docker** (opt-in `--docker`; only when the daemon and the FROM image are already local, since a pull is a
   download that needs the board's OK): `docker build --platform linux/amd64 --pull=false --no-cache` of the
   unpatched repo, then per config (no solution / solution) one container as root and one as uid 1000
   (`chown -R 1000 /app`, `setpriv`), `--network none`, both modes. This is the only replica of
   `offlineUidPassed`, root-only behaviour and the image build.
7. **Judge** (`TK/verifyTests/vtvsvf_judge.py`): parses every JUnit with the platform's own normalizer, computes the
   platform-shaped outputs and every R-V/R-F/R-E row, merges the static findings, writes the report.

### 3.4 Local replica vs platform (read before trusting a GO)
| Platform | Local default | Covered by |
|---|---|---|
| Linux x86_64, rustc 1.95.0 | macOS arm64, rustc 1.95.0 if installed | `--docker`; SolQ sim reads x86 asm for perf |
| root reference run + uid 1000 offline run | uid 501 (non-root) only | R-V9 WARN; R-K9 static; `--docker` |
| `--network none` | `sandbox-exec` remote deny | equivalent for tests (loopback allowed) |
| image-baked dependencies | `~/.cargo` cache | R-E1 flags gaps; never edit the task for them |
| runner v4.4 certification | static R-C1..R-C5 rules from every certification failure seen | calibrated on lalrpop-shared v19-v26 |
| wrapper version | `wrapper.py` d7769a15 (rollout grader, Oct 2026) | VS phase 1 itself is not public |
| (3 Dec) rollout grading resets pre-existing test files the agent edited, since late Nov | nothing ships `.harness-eval/restore/`, so a local grade of a real agent patch keeps its test edits | R-V14, by reading. A local grade of an agent patch that edits `src/**/test.rs` or `tests/**` over-predicts a base PASS |
Calibration on 26 Nov: stoolap v11d bundle -> static `GO (prechecks only); root review pending: 1 fn`
(`set_wal_files_mode`), 0 BLOCK (platform: prechecks 5/5, VT PASS); grmtools kh752jp1 -> R-C1 + R-C5 BLOCK (runner
v4.4 predictions: it passed on 3 Nov, before v4.4); judge parsing of the stoolap local JUnit gives P2P 2685 / F2P 24,
the platform's numbers; the selftest replays hbs, grmtools, lalrpop-recovery, flaky, predictable-name and (static)
glob /root, .cargo tracked/untracked and codegen-target-dir, and gets every verdict right. Full backtest: section 2b.

### 3.5 Light-build and disk rules (H-LOAD)
The script takes the heavy lock itself and exits 75 (nothing built) when it is held or when free disk is below the
floor. It never deletes anything except its own scratch tree and, in docker mode, its own image. On 26 Nov the
data volume had under 1 GB free, so a full stoolap run would be refused until regenerable output is cleared
(PLAYBOOK H-LOAD; the lead decides what to delete). `TK/verifyTests/disk_hint.sh --active <T>` (read-only, a few
seconds) lists cargo target/ dirs and leftover `vtvsvf-*` scratch trees by size and marks the active task's dirs
ACTIVE. Put its output in the not-run report so the lead can decide in one step.

---

## 4. PASS criteria (GO only when all hold; simulate strictly)
1. The toolkit self-test passed on this machine (once per toolkit change).
2. Static prechecks: 0 BLOCK. WARN items are read; [HIGH]-style judgment items go to M6, not here.
3. VT: nosol base exit 0, >0 tests, 0 failed, 0 errored; nosol new: JUnit present, >0 tests, 0 passing, exit != 0.
4. VS: sol base exit 0 and every P2P id passes; sol new exit 0, >0 tests, all pass, none skipped; every id of
   every run is in P2P or F2P (or skipped); every hidden `#[test]` fn is in F2P/P2P; Harbor oracle passes.
5. Runner certification rules R-C1..R-C5 clean.
6. VF: 6 runs per config, identical per-test outcomes in both configs and both modes.
7. All phases ran (`vt vs vf wrapper` in `meta.phases_done`), no R-E1 environment error.
8. The input sha256s in the report equal the four shas in STATE (or the fresh `shipd problems pull`).
9. Docker: if it ran, every docker row is green (root AND uid 1000, both configs); if it did not run, R-V12 is listed
   as NOT_SIMULATED, and every open R-V9/R-V13 site must be resolved before GO: a test that needs a permission error
   (or root-only state) to pass fails as root, so exclude it with a commented filter; one that does not goes into
   `<V>/root-reviewed.txt` as `<fn>  <reason>` (the lead or test-engineer writes it, never the sim agent). The judge
   enforces this: `VERDICT: GO (root review pending: ...)`, exit 3, is not a gate GO. R-K10 is never cleared by review.
10. Freshness: the GO is for the exact four files now on disk and was made by the current static toolkit.
   ANY edit to a test file (one line, a comment, a sha256 update, a file split) or to the other three parts needs
   a new static pass, every rule and the lint; never reuse an older GO. `gate_fresh.py` must print FRESH
   (`--need full` before VT/VS/VF). Evidence: the split that fixed stoolap test-v11e (R-T19) added the bare
   `include!` that failed VS on test-v11f (R-C1); no static pass ran between them.
Anything NOT_SIMULATED is not a GO blocker here but is named with its covering sim, and the lead may not open the
gate for a paid step whose covering sim is not GO (C4 table).

---

## 5. Report format
`report.json` (and the same content as `report.md`):
```json
{
 "verdict": "GO | NO-GO | NO-GO (incomplete: ...) | GO (prechecks only) | GO (root review pending: ...) - not a gate GO",
 "scope": "prechecks + verifyTests + verifySolution + verifyFlakiness",
 "inputs": {"testPatch": {"path": "...", "sha256": "..."}, "solutionPatch": {}, "dockerfile": {}, "description": {},
            "repo": "...", "commit": "...", "title": "...", "category": "..."},
 "environment": {"mode": "local|docker+local", "toolchain": "1.95.0", "nextest": "...", "network_sandbox": "sandbox-exec",
                 "uid": 501, "arch": "arm64", "flaky_runs": 6, "phases_done": ["static","vt","vs","vf","wrapper"]},
 "simulated": {
  "prechecks": {"stages": {"github_setup": {"status": "PASS"}, "problem_and_tests": {}, "plagiarism_review": {},
                           "dockerfile": {}, "solution_patch": {}}, "verdict": "PASS|FAIL"},
  "verifyTests": {"baselinePassed": true, "baselineTestResults": {"allPassed": true, "errored": 0, "failed": 0,
                  "passed": 2685, "skipped": 0, "total": 2685}, "newTestsPassed": false, "newTestResults": {},
                  "message": "...", "verdict": "PASS"},
  "verifySolution": {"baselinePassed": true, "newTestsPassed": true, "passToPassTests": [], "failToPassTests": [],
                     "harborOraclePassed": true, "offlineUidPassed": null, "offlineNonRootProxyPassed": true,
                     "message": "p2p: N tests, f2p: M tests. Harbor oracle passed.", "verdict": "PASS"},
  "verifyFlakiness": {"stable": true, "runs": 6, "withSolutionFlakyTests": [], "withoutSolutionFlakyTests": [],
                      "message": "...", "verdict": "PASS"}},
 "authorReport": {
  "blockingTitle": "BLOCKING: N issue(s)",
  "blocking": [{"id": "R-V5", "check": "verifySolution", "severity": "BLOCK", "basis": "platform", "where": "test.sh new (no solution)",
                "fields": [{"label": "Input", "value": "..."}, {"label": "Expected output", "value": "..."},
                           {"label": "Received", "value": "..."}, {"label": "Why", "value": "..."},
                           {"label": "Suggested change", "value": "..."}],
                "evidence": ["memory/olympus-grmtools-multistart.md:55-57"]}],
  "notBlockingTitle": "NOT BLOCKING (warnings, info)", "notBlocking": [],
  "notSimulated": [], "summary": "Found N blocking issue(s) and M non-blocking issue(s); K item(s) not simulated."}
}
```
The shape follows the platform `authorReport` (blocking / notBlocking items with the fields Input, Expected
output, Received, Why, Suggested change; `RAW` SolQ example `OW/tasks/stoolap-decimal/v11/solq-r2.json`), and the
`simulated` block uses the platform's own VT/VS/VF field names so it can be diffed against the paid RAW JSON.
The last line of `report.md` and of stdout is always `VERDICT: GO` or `VERDICT: NO-GO ...`.

After the paid check (if one runs), save its RAW as `<V>/<check>-r<N>.json` and diff it against `simulated`; any
mismatch is a calibration bug in this simulator and goes to qa-simulator before the next task.

---

## 6. Files
| File | Role |
|---|---|
| `TK/run-vt-vs-vf.sh` | the runnable simulator (phases 1-7 above) |
| `TK/prechecks/prechecks_static.py` | static prechecks + static runner-certification rules (R-G, R-D, R-T, R-K, R-S, R-C, R-V6/7/9/13); findings carry `basis` platform/team |
| `TK/verifyTests/vtvsvf_judge.py` | JUnit judge for VT/VS/VF, Harbor oracle, docker rows, report writer (`lists` and `judge`) |
| `TK/verifyTests/selftest.sh` | 40-second end-to-end self-test on a shell-only toy repo (good, hbs, grmtools, lalrpop-recovery, flaky, predictable-name) plus 15 static fixtures (glob /root filtered/unfiltered, .cargo tracked/untracked, codegen with/without per-run target dir; round 2: big hunk, split, bare include! with and without the `mod core` trigger, lint-only hit, gate freshness) |
| `TK/verifyTests/gate_fresh.py` | criterion 10: FRESH only when a static GO (and, with `--need full`, a full GO) exists for the exact four sha256s, made by the current `prechecks_static.py` + `lint-std-macros.sh` (fingerprint in `prechecks-static.json` `toolkit`) |
| `TK/lint-std-macros.sh` | pre-push lint: bare std macros in hidden `.rs`/`.lalrpop` files; same list as R-C1; called by the static pass |
| `TK/verifyTests/disk_hint.sh` | read-only list of regenerable dirs by size for an exit-75 disk refusal |
| `<V>/root-reviewed.txt` | optional, written by the lead/test-engineer: `<fn>  <reason>` for root-sensitive/Linux-only base tests read and cleared without docker |
| `TK/verifySolution/harness/{wrapper.py,runner.sh}` | the platform rollout grader, byte-identical copy of `OW/tools/harness/` (wrapper sha256 d7769a15...; the script refuses to run on a mismatch) |
| `checks/vt-vs-vf/bundle.env.example` | input template for `<V>/bundle.env` |
| `checks/vt-vs-vf/AGENTS.md` | instructions for the Paperclip agent that runs this |

### R-S12 scope (9 Dec 2026, stoolap-temp)
R-S12 now BLOCKs only when the changed file's unit tests are selected by the base targets (`in_base_scope`: `--lib`,
`--tests`, `--all-targets`, `--workspace`, or no target selection). Files outside base scope give one WARN. Calibration:
lalrpop-shared v26i (base selected lib tests; paid VS FAIL base_tests_in_solution_files) still BLOCKs; stoolap decimal
v15z (integration-only base targets, 59 changed files with #[test], VS PASS and accepted 3 Dec) now WARNs; backtest
outputs in the lead's scratch s12/.

### R-B9 (10 Dec, stoolap-sealed v1t): no repo-layout tests among the base (P2P) targets
The grader resets existing test files the agent edited, but it keeps test files the agent added. A base test that scans
tests/ (for example "every file in a group is a `mod` of its main.rs") therefore fails whenever the agent adds a
registered test file. The run is then graded FAIL_TEST_BROKEN with a verifier blocker (agent_blame_unfair=true).
BLOCK: any BASE_TARGETS entry whose tests read the tests/ directory tree (read_dir on tests, module-registration
or file-naming checks). Drop that target from the base targets.
