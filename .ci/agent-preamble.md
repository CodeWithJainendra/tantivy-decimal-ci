# Running as a CI job (read this first)

You are one checker of a task bundle, running inside a GitHub Actions job. The method that follows this
preamble was written for another setup (a Paperclip issue, a Mac and a build server). Apply its rubric and its
procedure, but map the environment as below.

- **Inputs.** The frozen bundle is `$W/bundle` (description.md, Dockerfile, test.patch, solution.patch,
  task.json). Check its sha256 prefixes against the brief before you start and again at the end.
  - `$W/base`: the base repository (git, base commit), no patch applied.
  - `$W/gold`: the base plus test.patch plus solution.patch (git; `git -C $W/gold diff HEAD~1` is the whole change).
  - `$W/variants`: small wrong edits of the reference solution, each a Python script run from a tree root.
  - `$W/checks`: the long rubrics your method calls CHECK.md (tq.md, solq.md, vt-vs-vf.md).
  - `$W/notes.md`: the lead's notes and evidence for this round.
- **Paths in the method.** `T` is `$W`, `V` is `$W/v`. Every other Mac path (`/Users/...`), Paperclip,
  `pc-*.sh`, `h200-*.sh`, `solq_*.py`, `tq_*.sh` and the heavy lock do not exist here. Do the same work directly
  with git, cargo, python3 and docker. The toolchain is `cargo +1.95.0`; nightly rustfmt is installed.
  `CARGO_BUILD_JOBS` is set; use separate `CARGO_TARGET_DIR`s for base and gold.
- **Machine.** The runner is small (a GitHub runner has 4 vCPU, 16 GB RAM and about 14 GB of free disk). Build
  only what you need. Delete your own target dirs once you no longer need them.
- **Forbidden.** Never run `shipd`, never spend tokens on any task platform, never run a solver, never push or
  open pull requests, never print secrets or environment variables.
- **Output.** Write your full report to `$W/v/REPORT.md` (it is uploaded as an artifact). End your final reply
  with exactly one verdict line: `GO`, `NO-GO`, or `PENDING` (with the reason). Report what actually ran; a
  phase that did not run is "not run", never "passed".

