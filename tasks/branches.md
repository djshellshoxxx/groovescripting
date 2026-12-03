# Branch consolidation

Remote snapshot verified on 2026-12-02 (America/Los_Angeles), against main
`7f9c35f3a53dc8998cbcbad2f93bde5105be2bb6`. All 14 non-main tips are already
ancestors of main. No open PRs or issues existed at discovery. No unique unmerged
implementation required recovery; historical branches were retained.

The current engineering batch uses one integration branch,
`codex/reliability-release-20261202`; detached worker worktrees do not add remote
branches. Consult its PR for current remote head and integration status.

| Branch | Snapshot tip | Ancestor of starting main |
| --- | --- | --- |
| `origin` | `7f9c35f3a53dc8998cbcbad2f93bde5105be2bb6` | yes |
| `origin/audit-hardening-20261005` | `2ce7011f45fcc5aaaf3b595f8590219ec2164847` | yes |
| `origin/audit-hardening-final-20261005` | `e8326aa1c79eafe7324654e52e349d47919b49f4` | yes |
| `origin/audit/windows-beta-hardening-20261012` | `b94e08bbbd1f2f76ce9f9a266808ddb9e040c78c` | yes |
| `origin/claude/bold-gates-m2yunj` | `2bde46f9a59f314bd200663761a79e2224d569f9` | yes |
| `origin/claude/confident-dirac-luoqd5` | `21faf8b212ff15d36f94ad6682ff7d108e3e0844` | yes |
| `origin/claude/ecstatic-fermat-um4s2y` | `dc7df00f8040c64bf0c0f99b8d11670537f71f95` | yes |
| `origin/claude/musical-project-builds-sn6l2d` | `1a8d08488cf5c41a71ad02ce3ef2eeae34952d8a` | yes |
| `origin/codex/consolidated-midi-drums` | `0d792e3b9371b306bdaf05f26fedc96f383a4b58` | yes |
| `origin/codex/groovescripting-integrated-release` | `33574c75e8fd73e990b53014243bd79cc2f87efc` | yes |
| `origin/codex/groovescripting-release-readiness` | `de97317d5f91a832315414d71f7694572e4553f5` | yes |
| `origin/docs/readme-and-wiki` | `784224babb018c177dc331632cee547c5fa79caf` | yes |
| `origin/feature-composition-tools-20261005` | `d757a36d48c9905ee0a50cb9d8f95176511f8482` | yes |
| `origin/fix/release-0.4.1-audit` | `afc319caa1dfa410746058698e5fc13d3f180b94` | yes |
| `origin/main` | `7f9c35f3a53dc8998cbcbad2f93bde5105be2bb6` | yes |
| `origin/qa/bounded-expression-recursion-20261012` | `5fea81ceb617dc59e48260d18ba4e5ff25123d3c` | yes |
