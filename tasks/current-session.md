# Engineering continuation — 2026-12-02

## Source, scope and ownership

Repository: `djshellshoxxx/groovescripting`, version `0.5.0` candidate.
Starting main: `7f9c35f3a53dc8998cbcbad2f93bde5105be2bb6`.
Integration branch: `codex/reliability-release-20261202`.
Local implementation checkpoint: `9be1e05` (connector publication may consolidate
local commits; compare the source tree and the corresponding PR for remote SHAs).

The owner authorized implementation, parallel review, testing, consolidation and
qualified integration. Preserve offline deterministic audio, current JSON/API
contracts, optional playback, and local CDL branding. Release tagging/publication,
physical playback and OS-volume acceptance remain separate from code integration.
Historical October work and audit details are retained in `docs/verification.md`
and `docs/audit/2026-10-30.md`.

## Verified work

| Work | Local checkpoint | Verification |
| --- | --- | --- |
| Bound track-offset alignment before silence allocation | `a9de3e3` | Four regressions failed before; 64 focused tests passed; independent reviews approved |
| Reject ambiguous cross-revision merge dimensions | `f727201` | 31 cases failed before; 93 focused tests passed; prevents silent preferred-edit loss |
| Portable stem filenames and export preflight | `4053d92` | 32 cases failed before; 58 output/atomic/mix tests passed; independent 36-test rerun passed |
| Retain per-voice full/wrap drum tails in projects and CLI | `8dc52b6`, `4c77bc7` | Project and real CLI PCM regressions failed before; 83 engine and 57 CLI/output tests passed |
| Linear musical assertion evaluation | `40e3741` | 256 events previously caused 32,640 dictionary comparisons; 65 focused tests passed |
| Avoid unused PCM buffers while tracing | `b0faa7a` | Three regressions failed before; 89 focused tests passed; independent three-test rerun passed |
| Immutable native build source and explicit candidate dispatch | `2792b96`, `4c77bc7` | 12 actual Bash/temporary-Git tests passed; publisher-stub CRLF issue found and repaired in fresh review |
| Avoid rereading inputs for unrequested mix stems | `4c77bc7` | Failing-before I/O regression; audio result preserved |
| Include release workflow and branding inputs in source distributions | `9be1e05` | Extracted-sdist test failure reproduced; manifest and ZIP inputs corrected; rebuilt/extracted sdist release tests: 12 passed |

Three implementation workers used isolated detached worktrees. Each change had
independent source review; a fresh reviewer checked the integrated diff and ran
108 selected tests plus 5,000 seeded alignment comparisons, all passing. All
implementation assignments are complete. Distribution QA is complete; all workers are finished. Root owns integration,
this ledger and GitHub writes.

## Qualification

- Full integrated suite: **430 passed in 108.27 seconds**.
- Exact CI coverage selection: **179 passed; 76.80% coverage**, above the 70% gate.
- Ruff and `git diff --check`: passed.
- Dependency audit: no known vulnerabilities in audited installed dependencies;
  the local project is absent from PyPI and was reviewed/tested from source.
- Wheel and sdist build: passed. Linux standalone executable build: passed.
- Clean wheel: all 15 helps plus 11 functional commands passed outside source.
- Linux executable: 35 invocations passed, including 19 functional commands.
- Rebuilt extracted sdist: all 12 shipped release tests passed.
- Documented offline recipes, reference generation and site JavaScript syntax passed.
- Native Windows/macOS CI must qualify the published PR head. Detailed evidence
  and hardware limitations are in `docs/verification.md`.

The first full-suite attempt was interrupted during an execution-service outage;
it is not a passing baseline. A later complete run passed without weakening tests.
Use `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` on shared hosts to bound native
thread usage. A transient disk-space warning occurred during review; subsequent
checks found several GiB free. Hardware was not exercised.

## Branch and release state

At discovery, there were no open PRs/issues and all 14 historical branch tips
were already ancestors of main. No unique branch work was discarded. See
`tasks/branches.md`. Starting-main CI run `46856080279` passed all 17 jobs;
Pages run `46856080299` passed. These are baseline evidence only.

The last published release was `v0.4.1`. Native candidate run `43981969456` failed
all four checkouts because a merged PR ref disappeared; the new workflow repairs
that source-selection defect. The single PR for this integration branch is the
authoritative source for remote head, checks and merge status. Require all source
and native checks plus independent review before merging; do not create a release
as a side effect. Historical branches were retained.

## Next execution prompt

Continue `djshellshoxxx/groovescripting`. Read `AGENTS.md`, this ledger,
`docs/verification.md` and the affected specs. Fetch current main and the single
`codex/reliability-release-20261202` PR; verify exact head/checks/merge state before
editing. Finish any failed source/native CI or extracted-package acceptance first,
then independently review and integrate only qualified changes. If already merged,
verify post-merge CI and select the next reproducible core defect from current
code instead of repeating completed fixes. Preserve deterministic audio and schema
compatibility, use disjoint worktrees, add failing-before regressions, and keep
one coherent integration branch/PR. Native Windows/macOS and physical playback
claims require actual evidence; no release tag/publication without authority.
Update this ledger with results, blockers and the next concise execution prompt.
