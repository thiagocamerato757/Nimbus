# AI-Powered Workflow: How Nimbus Is Being Built

> Progress through 2026-11-27. Updated from the implementation conversation, Git history, GitHub issues and merged pull requests.

## The setup

Nimbus is being built by one developer working with coding agents. The developer chooses the scope, resolves domain questions, reviews the results and controls integration.

| Role | Tool | Work recorded so far |
|---|---|---|
| Planning | Claude Code (terminal) | Design documents, glossary, architecture decisions and amendments recorded in PRs #1 and #3. The MVP specification lives in [`docs/spec/mvp.md`](docs/spec/mvp.md), moved from issue #2 on 2026-11-27. |
| Implementation | Codex | Issues #4–#10, tests, browser verification, evidence packs and pull requests. A fresh subagent handled each issue in sequence. |
| Review | Codex with two parallel review subagents | Independent Standards and Spec reviews of PRs #31 and #32, followed by a tested correction in PR #33. |
| Product decisions and integration | Developer | Catalog requirements, Override categories, the stable `dev` branch and feature-branch workflow. |

The project uses [SAIL Skills](https://github.com/SAIL-PUC-Rio/Agentic-Software-Engineering-Skills) from PUC-Rio's Software and AI Engineering Lab. Shared project guidance lives in [`AGENTS.md`](AGENTS.md), terminology in [`CONTEXT.md`](CONTEXT.md), and architecture decisions in [`docs/adr/`](docs/adr/).

For the implementation recorded here, the developer invoked `implement-sequential`. Each issue received a fresh subagent, TDD at the specification's agreed seams, a commit and a published evidence pack before the next issue started. The primary agent reviewed and published the evidence. Review used `code-review`, which ran its two axes in parallel.

## Task log

This log reconstructs completed work from the session and linked artifacts. “First try” means the first implementation attempt reached its checks without an unplanned fix or handoff. Expected TDD red tests do not count as failed attempts. Design interviews and specification amendments use N/A because acceptance evolved through human decisions.

Time comes from recorded execution timestamps. Claude rows cover the command through its final response, including interview waits. Codex issue rows cover the dedicated worker from task start to completion. Worker time and tokens exclude the primary agent's coordination, evidence publication and follow-up corrections, so they are partial task measurements. The review time covers the primary agent's review-and-correction turn; its token count covers the two reviewers only.

Tokens count input plus output, including cached input. Codex figures use the final cumulative counter before worker completion. Claude figures sum usage once per message id to avoid counting repeated response chunks. Cache tokens are already included in totals. Credits and monetary charges were unavailable in these records.

| Task | Agent | Worked first try? | Review fixes needed | Time | Tokens / credits | Notes |
|---|---|---|---|---|---|---|
| Design and architecture, PR #1 | Claude Code + developer | N/A — iterative design interview | Design notes reviewed before merge | 73m 59s — elapsed | 13,691,240 tokens; credits unavailable | Glossary, 33 ADRs, scope, acceptance examples and project guidance. [PR #1](https://github.com/thiagocamerato757/Nimbus/pull/1) |
| MVP specification and decision amendments | Claude Code + developer | N/A — spec and human amendments | Four ADR amendments recorded after the spec | 8m 21s — elapsed | 4,905,585 tokens; credits unavailable | MVP spec remains open because later milestones are pending. [Spec #2](https://github.com/thiagocamerato757/Nimbus/issues/2), [PR #3](https://github.com/thiagocamerato757/Nimbus/pull/3) |
| #4 — Walking skeleton | Codex subagent + primary agent | No — worker interrupted; primary completed | Primary agent completed UI and validation after subagent usage limit; browser selector corrected | 9m 48s — worker only | 1,471,905 tokens (worker only); credits unavailable | Hard Fearless draft across UI/API/SQLite, catalog generator. 10 Python tests and 1 browser journey passed at closeout. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/4#issuecomment-7203635811) |
| #5 — Second Title profile | Codex subagent | Yes — one worker completed the slice | Replaced League-specific test inputs with shared profile fixtures | 6m 13s — worker only | 1,331,246 tokens (worker only); credits unavailable | Six-player synthetic profile passed the same engine suite. Production engine needed no change. 17 Python tests and 1 browser journey passed. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/5#issuecomment-7203751602) |
| #6 — Local protection and live tabs | Codex subagent + primary agent | No — handoff and form-race correction | Migration backup added during review; primary agent fixed a form-reset race after usage limit | 10m 56s — worker only | 2,008,327 tokens (worker only); credits unavailable | Host/Origin/header checks, atomic stale-edit rejection, live tabs and WSL2 opening check. Final 27 Python tests and 2 browser journeys passed. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/6#issuecomment-7208103865) |
| #7 — Profile validation | Codex subagent | No — full-suite regression; later identity fix | Preserved optional catalog defaults after synthetic-profile regression; later identity gap fixed in PR #33 | 8m 40s — worker only | 1,771,024 tokens (worker only); credits unavailable | File/defect diagnostics and stored Character reference checks. 57 Python tests passed at closeout. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/7#issuecomment-7208339028) |
| #8 — Verified backups | Codex subagent | No — publication fix after initial checks | Publish backup filename only after integrity verification | 8m 52s — worker only | 1,913,993 tokens (worker only); credits unavailable | Manual backups, shared automatic interface, configurable retention and restore docs. Full suites passed with 61 Python tests and 3 browser journeys before the final correction; targeted API/browser checks passed afterward. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/8#issuecomment-7208474190) |
| #9 — Series settings | Codex subagent | No — browser labels needed correction | Browser accessible labels adjusted | 10m 59s — worker only | 2,845,188 tokens (worker only); credits unavailable | Formats, Draft Orders, Fearless combinations, Patch and official/scrim metadata. Legacy schema migration and backup restoration verified. 94 Python tests and 4 browser journeys passed. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/9#issuecomment-7208630985) |
| #10 — Rule checks and Overrides | Codex subagent | Yes — one worker completed the slice | Earlier test setup that relied on duplicates being allowed was updated for the new rule enforcement | 10m 55s — worker only | 3,267,902 tokens (worker only); credits unavailable | Skipped Bans, allow/warn/reject rules, acknowledged reasons and profile advice. 129 Python tests and 6 browser journeys passed. [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/10#issuecomment-7208797739) |
| Review of PRs #31 and #32; correction in #33 | Two Codex reviewers + primary agent | Yes — first correction passed its regressions | Missing/renamed profiles bypassed loading checks; duplicate profile ids silently replaced entries | 4m 26s — review + correction | 1,429,354 tokens (reviewers only); credits unavailable | Fixed by validating the complete profile identity set. 132 Python tests, mypy and Ruff passed. [PR #33](https://github.com/thiagocamerato757/Nimbus/pull/33) |

## What worked

- **Sequential closeout kept dependencies visible.** Issues #4–#10 were committed and had evidence published one at a time. Each worker received its issue's scenarios and agreed testing seams.
- **The second profile exposed assumptions early.** The shared engine tests now run against League of Legends and a synthetic six-player profile with consecutive ban turns and its own Characters. The initial second-profile slice required changes to test fixtures while the engine already handled the sequence.
- **Tests exercised normal entry points.** API tests use temporary SQLite databases. Playwright journeys enter drafts through the UI and cover locks, stale edits, backups, settings, Overrides and notices. Hypothesis checks determinism and locked-Character availability across profiles.
- **Evidence preserved limitations.** Packs link requirements to checks and retain failed attempts, environment constraints and the exact scope of final verification. The #8 pack distinguishes full-suite results from the targeted checks after its final correction.
- **Independent review found a missed case.** Both review axes identified the missing-profile failure despite the existing green suite. Three API regressions reproduced removed, renamed and duplicate identities before the correction.

## What didn't

- **Long-running subagents hit usage limits.** The #4 and #6 workers stopped before closeout. Their files remained available, and the primary agent completed implementation and verification. The interruption caused handoff work.
- **The sandbox blocked local test infrastructure.** API TestClient runs could hang and browser servers could fail to bind loopback sockets. The affected checks passed when rerun with the required execution permissions. A writable temporary uv cache was also needed in later work.
- **Browser tests exposed UI timing problems.** A form reset could clear the next turn's prepared selection during refresh. The correction coordinated the reset with the saved state and paused inputs during submission.
- **Passing tests left a profile-identity gap.** Character deletion was covered, but removing or renaming the entire profile still caused an unhandled error when reopening a Series. PR #33 added the missing validation and regression cases.
- **The initial branch workflow needed correction.** The first four implementation commits were made on local `main`. Before publication, they were moved to a feature branch and local `main` was realigned with its remote. The developer designated `dev` as stable, and subsequent implementation and fixes used separate branches targeting `dev`.
- **Some maintenance debt remains.** The Standards review flagged `App.tsx` as a possible Divergent Change smell because creation, draft entry, Overrides, backups and timeline rendering share one component. That observation remains a maintenance suggestion.

## Numbers

These counts describe the recorded work through merged PR #33. Test counts are snapshots of the growing suite and must not be added together.

| Measure | Recorded result |
|---|---|
| Implemented and closed issues | 7, covering #4–#10 |
| Published implementation evidence packs | 7, one per issue |
| Implementation PRs merged into `dev` | 2, [#31](https://github.com/thiagocamerato757/Nimbus/pull/31) and [#32](https://github.com/thiagocamerato757/Nimbus/pull/32) |
| Review correction PR merged into `dev` | 1, [#33](https://github.com/thiagocamerato757/Nimbus/pull/33) |
| Latest complete Python suite | 132 passed after the profile-identity fix |
| Latest complete browser suite | 6 passed at #10 closeout |
| Engine profiles in the shared suite | 2 |
| Text-only Characters in the initial generated catalog | 173, Data Dragon 16.23.1 |
| Review findings by axis | Standards: 1 P2 breach and 1 maintenance judgment. Spec: 1 P2 gap. Both axes identified the same P2 bug. |
| Recorded subagent usage-limit interruptions | 2, in #4 and #6 |
| Measured worker time for #4–#10 | 66m 23s total across seven sequential worker runs; primary-agent work excluded |
| Recorded worker tokens for #4–#10 | 14,609,585 total, including 14,041,216 cached input tokens; primary-agent and guardian usage excluded |
| Credits and monetary cost | Unavailable in local usage records |

The latest Python run emitted an upstream TestClient deprecation warning. The six-journey browser suite predates the backend-only profile-identity correction. Windows Edge 158.0.4370.45 verified opening the WSL2 app and loading its profile through the API; full draft and two-tab journeys ran in Chromium on WSL2.

## Lessons learned

1. Add a second profile before extending the rules engine. It makes Title assumptions visible while the implementation is still small.
2. Test the absence of an entire dependency as well as malformed entries inside it. Catalog checks did not cover a missing profile identity.
3. Record user decisions alongside implementation. The developer required a versioned, text-only Data Dragon generator that preserves existing entries and aliases. They also defined the four Override categories and required a note for Other.
4. Make operational assumptions explicit. The repeated Profile mismatch hint uses a communicated threshold of two Overrides of the same rule within one Series.
5. Verify persistence through restart and restoration. Snapshots, migrations, acknowledgements and checked backups need proof with saved data.
6. Keep the stable-branch convention in place before committing. Feature and correction branches now target `dev`.
7. Retain execution and usage records. Local Codex and Claude logs recovered elapsed time and token counts, including cached input. Separate worker measurements from coordination and handoff work, and obtain billing records to report credits or monetary cost.

The current result is a local drafting application with the first seven implementation issues complete. Issue #2 still tracks the broader MVP, including later data and Copilot milestones.

### Measurement sources

The recovered figures use the local Codex session JSONL records under `~/.codex/sessions/2026/11/26/` and `2026/11/27/`, matched by their `/root/issue4` through `/root/issue10` and review agent paths. Worker durations use `task_started` and the first `task_complete`; later session updates are excluded. Review wall time was 2026-11-27 14:04:23.269–14:08:49.167 UTC. Its reviewers consumed 644,023 and 785,331 tokens in parallel.

Claude design and spec figures come from session `1e23f704-68ea-4c8c-988a-88ee42307311`. Design spans 2026-11-26 19:23:34.020–20:37:32.731 UTC, and spec/amendments span 20:39:00.214–20:47:21.182 UTC. Setup and the later `/to-tickets` session are excluded from those rows. These timestamps measure elapsed intervals, including human or tool waits. The records provide usage counters rather than credit invoices.

## Ongoing recording

From 2026-11-27 onward, each implementation and review records timestamps, agent usage, verification outcomes and unplanned fixes as work proceeds. Closeout updates this file with measured time and tokens, with cache and partial-task scope identified. Available billing counters supply credits or cost; unavailable figures remain labelled explicitly. The execution instructions live in `AGENTS.md`.

The developer also requested a reminder to run `sail-skills:code-review` in Claude Code before merging implementation or correction branches. The developer accepted the Codex review of PRs #31 and #32 and its validated correction in PR #33, waiving an additional Claude Code review for this completed set. The Claude Code reminder applies to subsequent work.

## Sequential implementation #11–#14 — recorded scope

The developer invoked `implement-sequential` for [#11](https://github.com/thiagocamerato757/Nimbus/issues/11), [#12](https://github.com/thiagocamerato757/Nimbus/issues/12), [#13](https://github.com/thiagocamerato757/Nimbus/issues/13) and [#14](https://github.com/thiagocamerato757/Nimbus/issues/14). Coordination started at **2026-11-27 14:23:49 UTC** on `feat/issues-11-14`, based on `36a27a1` (merged PR #33). Existing edits to `AGENTS.md` and this document were preserved. One fresh Codex worker implements each issue; the primary agent owns dependency checks, decisions, evidence publication and this record. Workers do not overlap.

Measurement starts before implementation: the primary counter snapshot at 14:24:44.337 UTC was 142,625 input tokens (110,848 cached, already included) and 1,326 output tokens. This counter snapshot excludes earlier coordination, so its eventual delta is a partial primary measurement. Execution time starts at 14:23:49 UTC and includes decision waits and handoffs. Worker measurements start with each worker's own task. Provider counters are cumulative: use final minus baseline, never add successive snapshots. Monetary cost is unavailable; the provider reports no credit balance, which does not measure the monetary cost of this task.

Initial environment retries: GitHub network calls and branch creation required escalated execution; the installed `gh` rejects combined `--comments --json`, so comments were fetched through `gh api`; the unconfigured `python` shim was replaced by `python3`. The #11 worker encountered the known sandbox TestClient hang and was directed to repeat the run with execution permission. Expected TDD red tests are recorded separately from unplanned fixes.

Pending product decisions were presented for #11 (duplicate Character Violation carrier) and #13 (replay prefill). Claude Code review is **pending**: before merging this subsequent work, run `sail-skills:code-review` in Claude Code against the branch base. The waiver for PRs #31–#33 does not cover this branch.

### #11 closeout — 2026-11-27 14:38 UTC

- Implementation: `afc87d837ae029b014e52dba0ebd1015b8f690e1`, published on the feature branch. [Evidence pack](https://github.com/thiagocamerato757/Nimbus/issues/11#issuecomment-7221029756). Settled BS-010 functionality is implemented; overall issue/evidence status **PARTIAL** because the duplicate Character Violation carrier decision remains pending. #11 stays open.
- Worker interval: 14:25:42.965–14:37:33.422 UTC, **11m 50s**; primary coordination/publication excluded. One worker, no worker handoff or pause; human decision remained pending while settled work progressed.
- Fresh worker counter delta from zero through final sampled response (2026-11-27T14:37:49.009Z): **3,669,342 input + 23,929 output = 3,693,271 total tokens**, including **3,570,816 cached input** already included in input. Source: issue11 worker session `01a21d65-d52e-7b62-9406-2cdc2bcd2f09`; one final cumulative counter used, repeated snapshots excluded. Provider guardian usage is excluded from this worker figure. Credits/cost unavailable as task charges.
- Validation: **174 Python tests**, **7 Playwright journeys**, mypy, Ruff, frontend build/typecheck and whitespace checks passed. 80 reversal examples × 5 Fearless combinations × both profiles include acknowledgements. Schema migration, restart, historical Character references and backup restoration were verified through the API.
- First attempt: **No** for the complete verification run. The first full suite failed collection because new API/engine test modules shared a basename; renaming the engine test fixed it, and the full suite then passed. Sandbox TestClient hangs required escalation; a mistaken npm working directory and Ruff import/formatting issues were corrected. Expected TDD red tests are separate.
- Publication retry: plain HTTPS git push had no credential helper; repeating with the existing authenticated `gh auth git-credential` helper succeeded.
- Claude Code review: **pending**, required reminder before merging this branch.

### #12 closeout — 2026-11-27 14:55 UTC

- Implementation: `b50117afdbd731efdecae0815699d11ebcc70db0`, published on the feature branch. [Evidence pack](https://github.com/thiagocamerato757/Nimbus/issues/12#issuecomment-7221387778). Implementation complete; acceptance evidence **PASS**, issue closed before starting #13.
- One fresh worker, approximately 14:38:10–14:53:44.723 UTC (**15m 35s**, start approximate); first observed clock 14:38:27 gives **15m 18s** measured interval. No worker pauses/subagents; parent coordination/evidence excluded.
- Fresh worker counter from zero to final provider sample (2026-11-27T14:53:56.141Z): **5,018,734 input + 30,007 output = 5,048,741 total**, including **4,927,360 cached input**, already counted in input. Source: `rollout-2026-11-27T11-38-15-01a21d71-50bf-7131-ae4c-6458d304344d`; only final cumulative snapshot counted. Credits/task charges unavailable; provider guardian effort excluded from worker counters.
- Validation: **180 Python tests**, **8 Playwright journeys**, Ruff, strict mypy, TypeScript/build and whitespace passed. Cases include independent same-name Players, one current roster link, membership-change-preserving previous Lineup copy, historical assignments after removal, synthetic six-player profile, migration/backup compatibility and pool-reference protection. Backend full suite preceded final UI-only fixes; browser/build rerun passed after those fixes.
- First attempt: **No**. Migration checks exposed unstable legacy Team IDs and pre-existing additive tables on restore; fixed in scope. Type annotations/imports and browser selectors required corrections. Full browser run exposed stale Player query revisions after Series creation and reused layout selector; refresh coordination/control disabling and a dedicated editor layout fixed them. Expected TDD reds recorded separately.
- Claude Code review remains **pending** before merge.

### #13 settled-scope closeout — 2026-11-27 15:08 UTC

- Commit `7710bc5454438481b7336a7f62a035c3ba1c14b2` published. [Evidence pack](https://github.com/thiagocamerato757/Nimbus/issues/13#issuecomment-7221664981): **PARTIAL**, since replay prefill remains undecided and replay is not implemented. #13 stays open; #14 has not started because #13 is its native blocker.
- One fresh worker, **14:55:13–15:07:07 UTC, 11m54s**. No subagents or worker pauses; primary coordination/publication excluded.
- Fresh-session counter from zero through 2026-11-27T15:07:14.736Z: **4,146,829 input + 20,275 output = 4,167,104 total**, including **4,046,208 cached input** already in input. Source: `rollout-2026-11-27T11-55-09-01a21d80-c9c3-7d81-92e2-bfe3e0297b50`; each provider response counted once via final cumulative counter; guardians excluded. Credits/task charges unavailable.
- Validation: **193 Python tests**, **9 browser journeys**, final focused lifecycle journey, build/typecheck, mypy, Ruff and whitespace passed. The full browser run predates a final current-Voided-label fix; its focused journey and build passed afterward.
- First attempt: **No**. Initial full Python run had 189 passing tests and four restore/migration failures. Preserving pre-existing lifecycle columns fixed the regressions, followed by 25 passing focused checks and 193 passing full tests. Other retries: migration wiring, unsupported test format fixture, module basename collision, callback typing, browser accessibility/working-directory setup, and final Voided heading. Two engine examples shared one red run (minor TDD pacing deviation). No pre-existing migration regression assertions changed.
- Claude Code review: **pending** before merge.

### Sequence status and measured aggregate

[Draft PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34) targets `dev`; no merge was performed. #12 is complete/closed. #11 remains partial pending the duplicate-carrier decision. #13 remains partial pending replay prefill, and #14 is blocked by its open native dependency #13. This follows the requested `implement-sequential` gate: “a subissue is next only once every subissue that blocks it is closed.” Human clarification questions were sent early; no answers arrived during the measured interval. Settled work continued during the wait, with no worker overlap or idle handoff pause.

Measured task interval **2026-11-27T14:23:49+00:00–2026-11-27T15:08:45.763453+00:00**, **2696.763s (44m 56s)** elapsed, including coordination, tool waits, worker handoffs, evidence publication and concurrent waiting on product decisions. Not an active-compute timer. The snapshot excludes final documentation commit/push, final reply and subsequent waiting.

Primary full fresh-session usage through **2026-11-27T15:08:13.331Z**: **7,288,562 input + 23,592 output = 7,312,154 total**, including **7,134,336 cached input** already in input. Recovery confirmed the first primary counter was after task start, with no prior task counters; baseline zero therefore covers the initial coordination omitted by the earlier partial delta snapshot.

Observed primary + three fresh workers: **20,123,467 input + 97,803 output = 20,221,270 total tokens**, including **19,678,720 cached input**, already in input. Each session contributes its final cumulative counter once, a delta from the fresh-session zero baseline. Provider auxiliary guardian counters are excluded, so this is the observed agent total, not all provider effort. Monetary cost/billable credits unavailable; reported credit balance zero does not measure task charges. Exact source/cutoff counters are preserved in [`docs/evidence/issues-11-14-usage.json`](docs/evidence/issues-11-14-usage.json).

Claude Code review remains **pending**. Before merging #34, run `sail-skills:code-review` in Claude Code against `dev` (or the reviewed PR range). Existing user edits to `AGENTS.md` and the earlier sections of this file remain outside the implementation commits; only this task's appended record is staged at closeout.

## Confirmed-decision implementation follow-up — started 2026-11-27 15:22:25 UTC

The developer completed the `grill-with-docs` interview and explicitly confirmed the shared understanding for #11/#13. Confirmed documentation captures duplicate attribution and immediate correction impact, linked same-number Replays, explicit copy/new-draft choice, editable metadata, nonblocking Game Rule validation, scoped acknowledgement carryover with provenance, latest-attempt eligibility, and Fearless Locks only for higher Game numbers (including the requested Azir acceptance example). Implementation resumes sequentially with a fresh worker per issue and a new evidence pack before the next worker. The original #11–#14 request remains in scope; #14 becomes eligible after #13 closes.

Measurements restart at 15:22:25 UTC; primary counters use the last provider snapshot before this interval as baseline, workers use fresh-session zero baselines. Interview effort and earlier implementation are separate intervals. Counter sources, end deltas, handoffs, validation and unplanned fixes will be filled at closeout; billing charges are unavailable. Existing developer edits to AGENTS.md and earlier AI_SHOWCASE text remain unstaged. Claude Code review remains pending before merging PR #34.

### #11 completed after confirmation

- Commit `791c7f1d299020b622bad90aeeadef9c1f3edad6`; [new evidence PASS](https://github.com/thiagocamerato757/Nimbus/issues/11#issuecomment-7222190970); issue closed before the #13 worker started. Canonical #11/#13/spec #2 amendments and confirmed ADR/glossary/example changes were published first (docs commit `73ced90`). Historical partial packs retain their earlier revision scope.
- One fresh worker: **2026-11-27T15:24:50Z–2026-11-27T15:31:51.351475+00:00**, **421.351s (7m 1s)** worker-only. No worker pauses or child agents; primary work excluded.
- Worker delta from fresh-session zero through 2026-11-27T15:32:02.313Z: **1,789,911 input + 14,059 output = 1,803,970 total**, including **1,734,144 cached input**, already included in input. Source `rollout-2026-11-27T12-24-43-01a21d9b-dcfd-7c51-84a7-1ff28a20bca6`; final cumulative counter counted once, provider guardians excluded, monetary cost unavailable.
- Validation: **217 Python tests**, **12 browser journeys**, types/build/mypy/Ruff/whitespace passed. 18 new engine cases across both profiles and 6 API cases proved existing duplicate derivation; no engine/API production changes were needed. Four focused browser journeys cover same-Game duplicate feedback and cross-Game pick/ban impacts.
- First attempt: **No** for the initial new browser setup, which needed to open a collapsed Game detail. Then the intended missing-feedback red was established, implementation passed, and both complete suites passed on their first final run. No outstanding functional limitation; Claude Code review remains pending before merge.

### #13 completed after confirmation and provider-limit handoff

- Parent committed `7aee0701b1952ce1bf590a7eae748ed813c3752d` after the worker's usage-limit interruption. [New evidence PASS](https://github.com/thiagocamerato757/Nimbus/issues/13#issuecomment-7226219207); #13 closed before #14 started. All original lifecycle and confirmed replay claims have passing evidence, including the Azir HTTP/shared-engine example.
- Worker observed execution interval: **15:33:26–15:44:43.268 UTC**, **677.268s (11m17s)** through its last recorded command. One fresh worker, no child agents. It hit the provider usage limit before committing/reporting, so this is **not a first-attempt worker closeout**. Primary completed typing provenance, commit and evidence after the user's continuation. The known command gap **15:44:43.268–19:05:53 UTC** includes the provider-limit/continuation wait; it is not reported as active execution. Exact stop instant inside that gap is unavailable.
- Worker counter delta from fresh-session zero through 2026-11-27T15:44:43.698Z: **2,805,879 input + 22,885 output = 2,828,764 total**, including **2,736,640 cached input**, already in input. Source `rollout-2026-11-27T12-33-21-01a21da3-c475-7542-b8de-fa0d5d0dd8a6`; final cumulative counter once, primary handoff and provider guardians excluded. Monetary cost unavailable.
- Validation: **235 Python tests**, **13 browser journeys**, TypeScript/build, strict mypy, Ruff lint/global format and whitespace passed. Coverage includes schemas 1/4/5/6/7 backup/restore with child facts, no-default mode, editable prefill, immediate copy with Open/carried Violations, max-length reasons/provenance chains, stale writes, structural atomic rejection, replay eligibility and higher-number-only Locks. Full suites preceded a formatting-only correction in the task-owned #11 test; assertions were unchanged, no semantic suite repeat. Parent filled the post-handoff typing provenance gap with a successful strict mypy check.
- Unplanned fixes: read-only preview initially advanced Workspace version; fixed after a red test. Cwd/import/format retries retained in command records. No migration/assertion regressions remain. Parent-authorized format-only cleanup of #11 test included. Expected feature reds remain distinct from these retries and provider failure.
- Claude Code review remains pending before merging PR #34.

### #14 completed — sequence complete

- Commit `405ab7a1d0d2c3fa42ae4591ce31befcfc369e63`; [evidence PASS](https://github.com/thiagocamerato757/Nimbus/issues/14#issuecomment-7226507505). Optional First Selection recording/correction, default holder policy, explicit coupled first-pick Side mapping and snapshots implemented. #14 closed; #11–#14 are complete with individual PASS evidence packs.
- Fresh worker measured **2026-11-27T19:08:39+00:00–2026-11-27T19:23:45.183211+00:00**, **906.183s (15m06s)** worker-only. Initial read-only discovery roughly one minute before the worker's timer is excluded; do not treat this as total task effort. No worker pauses/child agents.
- Fresh-session usage through 2026-11-27T19:24:02.038Z: **5,694,676 input + 30,051 output = 5,724,727 total**, including **5,562,880 cached input**, already in input. Source `rollout-2026-11-27T16-08-25-01a21e68-aaf2-7840-8223-d967b5d1b43f`; final cumulative counter once, guardians excluded, monetary cost unavailable. This usage includes the worker's earlier discovery excluded by its elapsed timer.
- Final validation: **248 Python tests**, **15 Playwright journeys**, build/TypeScript, strict mypy (11 sources), Ruff, formatting (29 files) and whitespace passed. Full suites ran once after implementation. Added 6 shared-engine cases across both profiles, 7 API cases and 2 browser journeys; Replay regressions remain passing.
- First attempt: **No** for intermediate checks. Expected behavior reds separated from cwd/type/import/format corrections, accessible-label and reload/reselection fixture retries. No full-suite failure at final validation. Default-policy research used official Riot NACL26.6 sections 2.3.3.1 and 2.6.5.1 (league-specific previous-loser policy); generic LoL neutral `none` is expressly not a league-rule assertion. Official PDF/HTML extraction overcame web rendering failures; no secondary snippet used as authority. [Policy/source documentation](docs/first-selection.md).
- Claude Code review remains **pending** before merging [PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34).

### Follow-up measurement cutoff and final state

All requested implementation is complete: #11, #12, #13 and #14 are closed with individual PASS evidence linked in [draft PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34), targeting `dev`. No merge was performed. Final complete suites: **248 Python tests and 15 Chromium journeys**, plus build/types, strict mypy, Ruff lint/format and whitespace. Claude Code review is **pending**; run `sail-skills:code-review` in Claude Code against `dev` or the reviewed PR range before merging.

Resumed implementation measurement: **2026-11-27T15:22:25Z–2026-11-27T19:26:57.817066+00:00**, **14672.817s (4h 4m 32s)** elapsed. Observed no-command gap **2026-11-27T15:44:43.268452+00:00–2026-11-27T19:05:53+00:00**, **12069.732s**, includes the provider usage-limit/continuation wait and is excluded from the separate **2603.086s (43m 23s)** elapsed outside that gap. The latter still includes tool waits, coordination and handoffs; it is not an active-compute timer. The exact provider stop instant is unavailable. Final documentation commit/push and final reply fall after the measurement cutoff.

Primary task counter delta from the last provider snapshot before the resumed interval: **14,300,322 input + 43,593 output = 14,343,915 total**, including **14,192,896 cached input** already counted in input. The baseline excludes the earlier implementation and interview. Primary + the three fresh follow-up worker deltas total **24,590,788 input + 110,588 output = 24,701,376 total tokens**, including **24,226,560 cached input** already included in input. Each cumulative provider counter contributes one end-minus-baseline delta; worker baseline is zero, no overlapping snapshots are summed. Auxiliary provider guardians are excluded, so this is measured agent effort rather than all provider effort. Billing charges/credits spent are unavailable; a reported zero credit balance is not a cost measurement. [Exact counters, cutoff/source paths and provider limits](docs/evidence/issues-11-14-followup-usage.json).

The #13 worker's verification succeeded but its closeout failed on provider limit; primary completed commit/evidence. This handoff and its measurement scope are recorded above. Existing developer changes to AGENTS.md and earlier AI_SHOWCASE sections were preserved outside the task commits.

## Claude Code review of PR #34 — 2026-11-27

`sail-skills:code-review` ran in Claude Code against `origin/dev...e0eb1b7` (merge base `36a27a1`, 9 commits, 47 files). The Standards and Spec reviewers ran in parallel. Spec sources were #2 (BS-010, BS-011, BS-012) and tickets #11–#14. Claude review status: **completed, with changes requested**.

- Agents: a Claude Code primary agent and two parallel Claude reviewer subagents, Standards and Spec.
- First attempt: **No**.
  - The first try started at 19:30:29Z on Sonnet 5.5 and also began a full local check run.
  - The developer stopped it, switched to Opus 5.5 and invoked the review again at 19:32:23Z.
  - The first try produced no results. Its usage counters are unavailable.
- Time: 19:32:23Z–19:39:16Z UTC, **6m 53s** elapsed, including tool waits. The interrupted first try (19:30:29Z–about 19:32Z) is excluded.
- Usage, reviewers only, reported by the harness:
  - Standards: 96,043 tokens, 99s.
  - Spec: 143,743 tokens, 369s.
  - Total: **239,786 tokens**. The input/output/cache split and the primary agent's tokens are unavailable. Billing and credits are unavailable.
- Validation:
  - The full test suite was not re-run, because the developer stopped that run.
  - The Spec reviewer ran four scratch API probes against temporary databases. All four reproduced their defects.
  - The primary agent re-read the cited code for findings 1 and 2.
- Spec findings, worst first:
  1. Clearing after a voided later Game leaves the earlier Game stuck in Drafting, and a new Game can then start (BS-010, BS-011). Reproduced.
  2. A winner on a Game still in Drafting counts toward the Series score. Reproduced.
  3. A non-Replay Game after a void takes a new number, which the spec does not settle. Reproduced.
  4. Draft Positions cannot be edited when the draft is copied. Reproduced.
  5. Nit: the winner prompt's "Record and start" applies a holder prefill the analyst did not see.
- Standards findings: no hard breaches.
  - One undocumented revision exemption for `/replay-preview` in `workspace.py`.
  - Judgement-call smells: duplicated Lineup and structural checks, primitive and data-clump parameters, and a `RosterTeam` term that is missing from the glossary.
- Fixes: none applied; the review only reports.

## PR #34 review fixes — 2026-11-27

The developer decided how to resolve the Claude Code review findings above and asked for test-first fixes in this order:

1. One definition of "current Game".
2. Winner only on Drafted or Closed Games.
3. Numbering after a void.
4. A specific error for a copied draft with changed Draft Positions.
5. A display-only First Selection pre-fill.
6. Merged Structural Invariant checks.

- **Agents:** a Claude Code primary agent (Opus 5.5) with no subagents.
- **Time:** 19:41:52Z–2026-11-27T20:07:19Z UTC, elapsed, including test and tool waits.
- **Usage:** primary-agent token counters are unavailable in this session, and no subagent ran. Billing and credits are unavailable.
- **First attempt: No.**
  - One new API test corrected a pick to "skipped", which is structurally invalid. It was fixed to use another Character.
  - A scripted test edit spliced at stale offsets; the two seams were repaired by hand and checked in the diff.
- **Planned test changes.** Seven pre-existing Python tests and one browser journey encoded behavior the developer reversed: a winner on an incomplete Game, an ordinary Game after a void, a generic `invalid_turn` for a copied draft with changed positions, and the server applying the pre-fill. They were updated to the decided rules.
  - The Azir HTTP example was rebuilt with completed Games 1 and 2, because the old "voided Games 1 and 2 → Game 3" sequence is no longer possible.
- **Retired Characters.** The merged check keeps Retired Characters structurally valid, as ADR 0009 and #11 require ("a correction can deliberately choose a Retired Character"). Only live entry refuses them, and a test pins the difference.
- **Pre-fill.** The server never applies one; an omitted holder records none, so the field was not made required.
- **Validation:**
  - Python: 269 tests passed, 248 before plus 21 new runs counting parametrized cases. Both engine profiles were covered.
  - Browser: 16 Playwright journeys passed (15 before plus 1 new). The three changed or new journeys failed against the previous `App.tsx` and passed with the fix.
  - Static checks: Ruff lint and format, strict mypy, whitespace, and the frontend build passed.
- **Docs and tracker:**
  - ADR 0008 and ADR 0034 have dated amendments.
  - Design notes and `docs/first-selection.md` are updated.
  - #2 and #13 bodies have dated decision sections.
  - The remaining smells are listed in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).
- **Committed later.** These changes were committed after the third round, in `2632f51` (code and tests), `a3ec9dd` (docs and the spec move) and `c5f33d5` (this record), and pushed to PR #34.
- **Claude Code review:** run `sail-skills:code-review` again against `dev` before merging PR #34.

## PR #34 second round and Claude review — 2026-11-27

**Developer decisions applied:**
- Clearing a winner is allowed in any status. Only setting one is restricted to Drafted or Closed Games.
- Only the current Game can be voided (`void_not_current`), recorded as an ADR 0034 amendment.
- Copied Replay drafts accept Retired Characters, following the correction rule. The omitted holder means "none", as decided.
- The MVP spec moved from issue #2 to `docs/spec/mvp.md`. #2 now holds a short summary and a link.

**Fix run (20:10:00Z–20:16:17Z UTC, elapsed):**
- First attempt: **Yes**. The new tests failed first as intended and passed after the change.
- Python: 272 tests passed.
- Browser: 17 Playwright journeys passed, 1 new, for clearing a stored winner.
- Static checks: Ruff, strict mypy, whitespace and the build passed.
- Agents and usage: the Claude Code primary agent (Opus 5.5) only. Primary-agent tokens and billing are unavailable.

**Review run (`sail-skills:code-review` against `dev`, 20:16:17Z–20:22:03Z UTC, elapsed):**
- Scope:
  - The working tree against merge base `36a27a1`, so the uncommitted fixes are included.
  - `AGENTS.md` and `AI_SHOWCASE.md` are excluded, and the untracked `docs/spec/mvp.md` is included.
- Agents and usage:
  - Standards reviewer: 67,735 tokens.
  - Spec reviewer: 131,721 tokens.
  - Total: 199,456 tokens, reviewers only, as reported by the harness. The split and billing are unavailable.
- Status: **changes requested**. The primary agent checked the ADR 0010 conflict, the weakened test and the missing gate in the code.
- Spec findings:
  1. A Replay is created after the Series has ended, with no `series_ended` gate (reproduced). This is a spec gap, so the developer decides.
  2. The BS-011 API test "voiding creates no locks in later Games" now checks only the same-number Replay, so it passes either way (reproduced). The primary agent weakened it in the second round.
  3. The stored-winner note shows on Voided Games with the wrong reason.
  4. Live entry on a Voided current Game returns "draft complete".
- Standards findings:
  - Hard: ADR 0010 still says the next Game may follow a Voided one, with no amendment.
  - Judgement:
    - ADR 0034 line 13 is not marked as replaced.
    - "Current Game" is missing from CONTEXT.md.
    - Smells: repeated "Drafted or Closed" test; contiguity check outside `structural_error`; inline message switch; `void_game` return value unused; nested ternary in `App.tsx`.
- Fixes: none applied yet; awaiting developer decisions.

## PR #34 third round — 2026-11-27

**Developer decisions applied:**
- A Replay follows the same `series_ended` gate as an ordinary next Game, tested in both directions.
- BS-011 lock coverage is restored at the API and browser level.
- ADR 0010 and ADR 0034 are amended.
- The Voided-Game stored-winner note is corrected, and live entry on a Voided Game returns `game_voided`.
- "Drafted or Closed" is one function (`is_drafted_or_closed`), and the one-action-per-turn invariant is folded into `structural_error`.
- "Current Game" is added to `CONTEXT.md`.
- The remaining smells are added to #35.

**Run:**
- Time: 20:25:13Z–2026-11-27T20:40:26Z UTC, elapsed, including test waits.
- Agents and usage: the Claude Code primary agent (Opus 5.5) only. Primary-agent tokens and billing are unavailable.
- **First attempt: No.**
  - One new browser journey used a Series Format the profile does not allow (Fixed-length 3).
  - The same journey did not open the collapsed current Game before clicking Void.
  - Both were fixed in the journey; no product code changed.
- **Planned test changes:** two existing correction engine tests built drafts with gaps, which the folded one-action-per-turn invariant now rejects. They now record skipped bans before the pick, as live entry does, and one now asserts that a gap is rejected.

**Validation:**
- Python: 277 tests passed.
- Browser: 19 Playwright journeys passed.
- Static checks: Ruff, strict mypy, whitespace and the build passed.
- Mutation checks:
  - The restored BS-011 API test fails when voided Games lock later Games.
  - The Replay-gate journey fails without its UI guard.

## Claude Code review of PR #34 after the third round — 2026-11-27

[PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34) was pushed at `c5f33d5` (`git push origin feat/issues-11-14`, using `gh` as a one-off credential helper). `sail-skills:code-review` then ran against `origin/dev...c5f33d5`: merge base `36a27a1`, 12 commits, 51 files. The developer's uncommitted `AGENTS.md`/`AI_SHOWCASE.md` edits were outside the diff.

- **Agents and usage:**
  - Claude Code primary agent (Opus 5.5), plus two parallel Claude reviewers.
  - Standards reviewer: 86,939 tokens, 111s.
  - Spec reviewer: 149,759 tokens, 380s.
  - Total: 236,698 tokens, reviewers only, as reported by the harness. The split, primary-agent tokens and billing are unavailable.
- **Time:** 20:44:20Z–20:51:32Z UTC, elapsed.
- **Verification:**
  - The Spec reviewer reproduced finding 1 with one scratch TestClient script against a temporary database.
  - The primary agent re-read `api.py:340-356` and this file's third-round section.
  - No suites were re-run. The last full runs (277 Python tests and 19 Playwright journeys, plus Ruff, strict mypy and the build) are recorded above.
- **Claude review status: completed, changes requested.**
- **Spec findings:**
  1. Starting a Game in an ended Series whose current Game is Voided returns `replay_required`, while `/replay` returns `series_ended` (reproduced). `replay_required` is checked before the ended gate.
  2. The Replay `series_ended` gate exists only at the API, not at the engine seam.
  3. A Game sent back to Drafting with a stored winner lists only "draft" as missing (nit).
  4. The Replay panel keeps the version captured when it opened, so another save while it is open makes every retry return `stale_version`. This dates from `7aee070`; it was read only.
  5. Minor: `replay-preview` never bumps the version, and an edit with only a holder clears the stored First Selection choice.
- **Standards findings:**
  - Hard: the third-round section above lacks PR, evidence and review-status links and its verification commands. This section supplies them. The "Not committed" line in the review-fixes section is out of date: those changes are in `2632f51`/`a3ec9dd`/`c5f33d5`.
  - Judgement calls:
    - `create_replay` checks the latest attempt by hand instead of using `current_game`.
    - `check_entry` has `game_voided`/`draft_complete` branches the API pre-empts.
    - `start_game` restates the `can_start_next` parts.
    - The UI copies `is_drafted_or_closed` and the Draft Position comparison.
    - In `derive_progress`, the list named `drafted` also holds Closed Games.
    - A Retired Character returns `unknown_character`.
    - `from error` and `from None` are mixed.
- **Fixes:** none applied; awaiting the developer.

## PR #34 fourth round — 2026-11-27

[PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34). Developer decisions on the third review:

- **Spec 1, fixed at the root.**
  - The engine's ordered gate is `next_game_block`: `series_ended`, `replay_required`, `draft_incomplete`, then `series_full`.
  - `can_start_next` and `start_game` both use it.
  - `create_replay` uses `current_game` through `replay_block`.
  - The ADR 0010 wording is corrected.
- **Spec 2.** The ended gate holds at the engine seam for both starting and replaying.
- **Spec 3.** The missing list shows everything still needed to reach Closed. A stored winner that does not count yet is a note.
- **Spec 4.** A stale Replay setup reloads, rebases its version, lists what changed, and saves on the next try.
- **Spec 5.** Holder and choice go together: keeping the holder keeps the stored choice, and changing it clears the choice. The timeline form sends the choice only when changed.
- **Other.** The out-of-date "Not committed" line is corrected. The UI copies of server rules and the remaining judgement calls are in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Run:**
- Time: 20:54:26Z–21:06:07Z UTC, elapsed.
- Agents and usage: the Claude Code primary agent (Opus 5.5) only. Primary-agent tokens and billing are unavailable.
- **First attempt: No.** A scripted edit dropped the `is_drafted_or_closed` import still used by the winner route. Ruff and mypy caught it before any test run, and it was restored.

**Validation:**
- `uv run --frozen pytest -q tests`: 285 passed.
- `npx playwright test`: 20 passed.
- `ruff check` and `ruff format --check`, `mypy`, `git diff --check` and `npm run build`: passed.
- Mutation check: the stale-Replay journey fails without the rebase.
- The new tests failed before their fixes, including the reproduced conflicting-rejection case.

**Claude review:** pending. Per the developer's stopping rule, the next review covers only this round's diff. If it has no reproduced Spec finding, PR #34 is merged and anything else goes to #35.

## Claude Code review of PR #34 fourth round — 2026-11-27

`sail-skills:code-review` ran on this round's diff only, `c5f33d5...e799c56`: commits `d521109`, `fd1b9e2` and `e799c56` of [PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34). The fix issues are [#13](https://github.com/thiagocamerato757/Nimbus/issues/13) and [#14](https://github.com/thiagocamerato757/Nimbus/issues/14). The reviewers ran from 21:06:27Z to 21:10:27Z (session transcript); there was no handoff pause between the push and the review.

- **Agents and usage:**
  - Claude Code primary agent (Opus 5.5), plus two parallel Claude reviewers.
  - Standards reviewer: 63,631 tokens, 97s.
  - Spec reviewer: 82,266 tokens, 227s.
  - Total: 145,897 tokens, reviewers only, as reported by the harness. The split, primary-agent tokens and billing are unavailable.
- **Verification:**
  - The Spec reviewer reproduced findings 1–3, using a scratch Playwright config and a scratch pytest with temporary data.
  - The primary agent re-read `App.tsx` `rebaseReplay`, the 1-second poll in `useLiveQuery.ts`, and `api.py` `edit_first_selection`.
- **Claude review status: completed, changes requested.**
- **Stopping rule:** there are reproduced Spec findings, so PR #34 was **not** merged.
- **Spec findings:**
  1. **Stale Replay panel (reproduced).** It usually shows no changes. Its baseline is the current render's Series, which the 1-second poll has already updated. The committed journey passes only because it clicks within about a second, so it is timing-dependent.
  2. **Timeline First Selection form (reproduced).** It still shows the old choice after the holder changes, but the save stores no choice. The analyst can't record "B chose side" in one save.
  3. **Choice saved with no holder (reproduced).** It is accepted, then cleared when a holder is first added.
  4. Read only: the spec says "one engine gate", but `replay_block` repeats the ended check.
  5. Read only: no engine test pins the `series_full` position in the gate order.
- **Standards findings:**
  - Hard: the fourth-round record lacks issue links (#13/#14), commit evidence and the pause/handoff note; this section supplies them. The time formats are also mixed.
  - Judgement calls:
    - `replay_block` duplicates the ended check, and `next_game_block` computes the gate twice.
    - `GATE_MESSAGES` also holds a copy rule.
    - The `replay_unavailable` text differs between the API and `i18n.ts`, and the i18n text uses the non-glossary word "attempt".
    - The holder/choice rule lives in the route.
    - `save()` grew a fifth positional parameter.
- **Fixes:** none applied; awaiting the developer.

## PR #34 fifth round — 2026-11-27

[PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34). The fix issues are [#13](https://github.com/thiagocamerato757/Nimbus/issues/13) and [#14](https://github.com/thiagocamerato757/Nimbus/issues/14). Remaining smells are in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Pause and handoff:** the fourth-round reviewers finished at 21:10:27Z. The developer's decisions arrived, and this round started at 21:14:16Z. No agent ran in between.

**Developer decisions applied:**
- **Finding 3, option A.** A choice always belongs to a holder. `record_first_selection` is one engine rule used by Start Game, Replay and timeline edits, and a choice without a holder is rejected everywhere with `choice_without_holder`.
- **Finding 2.** The UI disables the choice until a holder is selected and clears it when the holder changes.
- **Finding 1.** The stale Replay setup compares against its own baseline, the Series as it was when the setup opened or last rebased. Its journey waits until the live refresh shows the other edit.
- **Gate.** `replay_block` reuses the ordered next-Game gate, the Series outcome is computed once, and an engine test pins `series_full` last.
- **Text.** The `replay_unavailable` text uses glossary terms in both the API and the UI.

**Run:**
- Time: 21:14:16Z–21:26:13Z UTC, elapsed.
- Agents and usage: the Claude Code primary agent (Opus 5.5) only. Primary-agent tokens and billing are unavailable.
- **First attempt: No.** My new stale-panel assertion expected the generic stale-edit error. The successful preview reload clears that error, and the panel's change notice replaces it, so the assertion now checks the notice.
- **Planned test change:** the First Selection journey no longer selects a choice after clearing the holder, because that field is now disabled.

**Validation:**
- `uv run --frozen pytest -q tests`: 290 passed.
- `npx playwright test`: 20 passed.
- `ruff check` and `ruff format --check`, `mypy`, `git diff --check` and `npm run build`: passed.
- Mutation check: with the screen's Series as the baseline, the stale-panel journey fails.
- The new tests failed first.

**Evidence:** commits [`0a536d8`](https://github.com/thiagocamerato757/Nimbus/commit/0a536d8), [`c0d8133`](https://github.com/thiagocamerato757/Nimbus/commit/c0d8133) and [`8162e0e`](https://github.com/thiagocamerato757/Nimbus/commit/8162e0e).

**Claude review:** pending; it covers this round's diff only, under the same stopping rule.

## Claude Code review of PR #34 fifth round — 2026-11-27

`sail-skills:code-review` ran on this round's diff only, `e799c56...8162e0e`: commits [`0a536d8`](https://github.com/thiagocamerato757/Nimbus/commit/0a536d8), [`c0d8133`](https://github.com/thiagocamerato757/Nimbus/commit/c0d8133) and [`8162e0e`](https://github.com/thiagocamerato757/Nimbus/commit/8162e0e) of [PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34), for issues #13 and #14.

- **Time:** 21:26:32Z–21:30:12Z UTC, about 3m 40s elapsed. There was no pause between the push and the review.
- **Agents and usage:**
  - Claude Code primary agent (Opus 5.5), plus two parallel Claude reviewers.
  - Standards reviewer: 59,680 tokens, 73s.
  - Spec reviewer: 78,921 tokens, 199s.
  - Total: 138,601 tokens, reviewers only, as reported by the harness. The split, primary-agent tokens and billing are unavailable.
- **Verification:**
  - The Spec reviewer ran the 3 new pytest tests (5 passed) and two scratch Playwright journeys with their own temporary data directory. These reproduced findings 1 and 2.
  - The primary agent re-read `App.tsx:76-78` and `App.tsx:487`.
- **Claude review status: completed, changes requested.** There are reproduced Spec findings, so PR #34 was **not** merged.
- **Spec findings:**
  1. **"B chose side" still cannot be recorded in one save when A had chosen side (reproduced).** The timeline form sends the choice only when it differs from the stored one, so the engine sees a new holder and clears it.
  2. **A choice survives when a pre-filled holder changes (reproduced, setup form).** A live refresh changes the shown holder without the analyst's input, so the setup could record "A chose side", which nobody entered. The Replay setup has the same pattern (read only).
  3. Read only: a legacy holderless choice makes an empty API edit fail with `choice_without_holder`.
- **Standards findings:**
  - Hard: the fifth-round record names its evidence without commit links, and the fourth review lacks an end time with seconds.
  - Judgement calls:
    - `choice_without_holder` is an absolute rule without an ADR note (ADR 0010: "Only Structural Invariants are absolute").
    - The spec bullet has no "(amends …)" tag.
    - `_Outcome` mirrors `SeriesProgress` under other names.
    - `record_first_selection` takes a field-name dict.
    - `except ValueError` maps every error to one message.
    - The controlled/uncontrolled branching in `FirstSelectionFields` is repeated per field.
- **Fixes:** none applied; awaiting the developer.

## PR #34 sixth round — 2026-11-27 to 2026-11-28

[PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34), issues [#13](https://github.com/thiagocamerato757/Nimbus/issues/13) and [#14](https://github.com/thiagocamerato757/Nimbus/issues/14); remaining smells in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Developer decisions applied:**
- The UI sends holder and choice exactly as displayed.
- The setup and Replay forms take their pre-fill once, when they open. A later result is offered with Apply, and only Apply or the analyst changes a field.
- An edit is rejected only when it would create a choice without a holder. Migration 10 clears stored ones, logging each, after a verified backup.
- "Choice without holder" is a Structural Invariant (ADR 0009 and 0010 amendments). The spec bullet has its "(amends …)" tag.

**Run:**
- Time: 2026-11-27T21:32:52Z to the review start, UTC.
- **Pause:** 2026-11-27T21:32:52Z–2026-11-28T02:23:41Z (4h 50m 48s), with no commands, until the developer sent "continue".
- Agents: the Claude Code primary agent only (Sonnet 5.5).
- **First attempt: No.** A scripted engine edit did not match the formatted source and wrote nothing, so it was redone. Lint then asked for combined `with` statements in the new migration test.
- Planned test change: the coupled-profile journey expected a background result to change the holder, which this round reverses. It now expects the offer and applies it.

**Validation:**
- `uv run --frozen pytest -q tests`: 293 passed.
- `npx playwright test`: 22 passed.
- `ruff check`, `ruff format --check`, `mypy`, `git diff --check` and `npm run build`: passed.
- The new engine, migration and journey tests failed first. The new journeys also fail against the previous `App.tsx`.

## Primary-agent usage for the PR #34 review and fix rounds

Source: session transcript `08b0379a-9ce6-4010-9823-48089e53b9dc`, with each provider response counted once by message id. This replaces the "primary-agent tokens unavailable" notes above. Subagent figures stay as reported in each section, and billing and credits are unavailable. Input is uncached input plus cache writes plus cache reads.

| Interval (UTC, 2026-11-27) | Work | Input | of which cache read | Output |
|---|---|---|---|---|
| 19:30:00–19:41:52 | First review (includes the interrupted attempt) | 1,021,744 | 874,870 | 17,433 |
| 19:41:52–20:10:00 | Fix round 1 | 10,289,213 | 10,114,199 | 77,850 |
| 20:10:00–20:25:13 | Fix round 2 and review | 4,222,886 | 4,186,420 | 28,611 |
| 20:25:13–20:44:20 | Fix round 3 | 7,348,335 | 7,310,185 | 30,255 |
| 20:44:20–20:54:26 | Review after round 3 | 2,387,802 | 2,372,039 | 15,669 |
| 20:54:26–21:06:07 | Fix round 4 | 5,168,943 | 5,134,809 | 29,347 |
| 21:06:07–21:14:16 | Review of round 4 | 1,955,488 | 1,941,096 | 10,943 |
| 21:14:16–21:26:14 | Fix round 5 | 4,477,419 | 4,456,755 | 19,478 |
| 21:26:14–21:32:52 | Review of round 5 | 2,049,425 | 1,679,494 | 13,954 |

## Claude Code review of PR #34 sixth round — 2026-11-28

`sail-skills:code-review` ran on this round's diff only, `8162e0e...36fb724`: commits [`bb85bf2`](https://github.com/thiagocamerato757/Nimbus/commit/bb85bf2), [`06d67fd`](https://github.com/thiagocamerato757/Nimbus/commit/06d67fd) and [`36fb724`](https://github.com/thiagocamerato757/Nimbus/commit/36fb724) of [PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34), for issues #13 and #14.

**Completion of the sixth-round record:**
- Elapsed: 2026-11-27T21:32:52Z–2026-11-28T02:37:12Z (5h 4m 20s). Excluding the 4h 50m 48s pause, 13m 32s.
- Primary-agent usage: 5,441,684 input tokens, of which 5,048,785 cache read, and 22,943 output (session transcript, each response once). No subagents. Billing and credits are unavailable.
- Evidence: the three commits above.

**Review run:**
- Time: 02:37:20Z–02:40:54Z UTC, about 3m 34s.
- Reviewers (session transcript):
  - Standards: 308,013 input, of which 220,655 cache read, and 5,656 output.
  - Spec: 735,188 input, of which 639,252 cache read, and 14,947 output.
- Primary agent during the review, up to this record: 816,976 input, of which 808,620 cache read, and 4,248 output. Billing and credits are unavailable.
- Verification: the Spec reviewer ran a two-test scratch Playwright probe with its own data directory and ports, reproducing both findings. The primary agent re-read `App.tsx` `launchGame` and the Apply handler. No suites were re-run.
- **Claude review status: completed, changes requested.** There are reproduced Spec findings, so PR #34 was **not** merged.

**Spec findings:**
1. "Record winner and start" can change the shown holder without clearing the choice, so a choice the other Team's holder never made is saved (reproduced).
2. After Apply, "Record winner and start" treats the holder as a manual pick, so it starts at once without showing the new pre-fill (reproduced; depends on interpretation).
- The primary agent also notes that the spec sentence letting "Record winner and start" take the new pre-fill by itself was its own interpretation, not a developer decision.

**Standards findings:**
- Hard: the sixth-round record lacked elapsed time, usage, evidence links and review status; supplied above.
- Judgement calls:
  - "Suggestion" is a glossary term for Copilot options and is reused here for the pre-fill.
  - The two forms repeat the offer-and-apply logic.
  - The setup form's reset is split between render and an effect.

**Fixes:** none applied; awaiting the developer.

## PR #34 seventh round — 2026-11-28

[PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34), issues [#13](https://github.com/thiagocamerato757/Nimbus/issues/13) and [#14](https://github.com/thiagocamerato757/Nimbus/issues/14); remaining smells in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Developer decision (option A):** only the analyst's own change or Apply moves the holder. A different First Selection pre-fill from "Record winner and start" starts no draft and is offered. The spec sentence about an automatic update, which the primary agent had added without a decision, is removed.

**Changes:**
- One reducer (`frontend/src/firstSelectionForm.ts`) holds the logic of the setup, Replay and timeline forms. The timeline form uses it too, so the choice-clearing rule exists once.
- Vitest added with 15 unit tests (`npm run test:unit`).
- "Suggestion" renamed to "First Selection pre-fill"; the term is added to `CONTEXT.md`.
- The sixth review record was committed first, in `f2bf985`.

**Run:**
- Time: 2026-11-28T02:45:07Z–2026-11-28T02:54:19Z, 9m 12s elapsed. No pause.
- Agents: the Claude Code primary agent only (Sonnet 5.5).
- Usage: 4,783,484 input tokens, of which 4,756,742 cache read, and 18,983 output (session transcript, up to this record). Billing and credits are unavailable.
- **First attempt: No.** One new journey changed a winner from outside after the analyst had edited the form, so the save was correctly rejected as stale; the journey's step order was fixed.
- Planned test change: the "Record winner and start" journey expected the automatic holder update, which this round removes.

**Validation:**
- `npm run test:unit`: 15 passed. They failed before the module existed, and three planted reducer bugs are each caught.
- `npx playwright test`: 24 passed.
- `uv run --frozen pytest -q tests`: 293 passed.
- `ruff check`, `mypy`, `git diff --check` and `npm run build`: passed.

**Claude review:** pending; it covers this round's diff only, under the same stopping rule.

## Claude Code review of PR #34 seventh round — 2026-11-28

`sail-skills:code-review` ran on this round's diff only, `36fb724...027ff52`: commits [`f2bf985`](https://github.com/thiagocamerato757/Nimbus/commit/f2bf985), [`0a651dd`](https://github.com/thiagocamerato757/Nimbus/commit/0a651dd), [`40065a7`](https://github.com/thiagocamerato757/Nimbus/commit/40065a7) and [`027ff52`](https://github.com/thiagocamerato757/Nimbus/commit/027ff52) of [PR #34](https://github.com/thiagocamerato757/Nimbus/pull/34). `0a651dd` and `40065a7` are the evidence for the seventh round.

- **Time:** 02:54:32Z–02:57:21Z UTC, about 2m 49s.
- **Usage (session transcript):**
  - Standards reviewer: 305,349 input, of which 235,236 cache read, and 5,459 output.
  - Spec reviewer: 515,818 input, of which 423,917 cache read, and 16,128 output.
  - Primary agent from the review start to this record: 901,201 input, of which 891,306 cache read, and 5,269 output.
  - Billing and credits are unavailable.
- **Verification:** the Spec reviewer ran a four-test scratch Playwright probe with temporary data (4 passed). The primary agent re-read the notice reset in `App.tsx`.
- **Claude review status: completed. No reproduced Spec violation**, so the developer's stopping rule allows the merge.
- **Sent to [#35](https://github.com/thiagocamerato757/Nimbus/issues/35):**
  - One reproduced cosmetic issue: the "draft has not started" notice stays after the analyst picks the offered holder by hand.
  - Two interpretation-dependent Spec observations and the Standards findings.

## First Selection stop rule, item 34 — 2026-11-28

[PR #36](https://github.com/thiagocamerato757/Nimbus/pull/36) to `dev`, commit [`26a9468`](https://github.com/thiagocamerato757/Nimbus/commit/26a9468); follows #14 and PR #34. Item 34 of [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

- **Task:** the draft stops when the recorded result's pre-fill names a Team other than the holder shown, and starts when there is no pre-fill.
- **Agents:** the Claude Code primary agent only (Sonnet 5.5).
- **Time:** 2026-11-28T03:02:18Z–2026-11-28T03:08:18Z, 6m 0s elapsed, no pause.
- **Usage:** 2,355,120 input tokens, of which 2,345,886 cache read, and 8,689 output (session transcript, up to this record). Billing and credits are unavailable.
- **First attempt: Yes.** No unplanned retries.
- **Validation:** `npm run test:unit` 18 passed; `npx playwright test` 25 passed; `uv run --frozen pytest -q tests` 293 passed; `npm run build` and `git diff --check` passed. Three unit tests failed first, and the new journey fails without the `App.tsx` wiring.
- **Claude review:** pending; run `sail-skills:code-review` against `dev` before merging PR #36.

## Claude Code review of PR #36 — 2026-11-28

`sail-skills:code-review` ran on [PR #36](https://github.com/thiagocamerato757/Nimbus/pull/36) against `dev` (`origin/dev...26a9468`, base `56305de`).

- **Time:** 03:11:04Z to this record; reviewers 03:11:25Z–03:13:03Z.
- **Usage (session transcript):**
  - Standards reviewer: 235,061 input, of which 171,041 cache read, and 4,346 output.
  - Spec reviewer: 537,383 input, of which 460,101 cache read, and 9,981 output.
  - Primary agent from the start to this record: 1,925,134 input, of which 1,915,378 cache read, and 6,693 output.
  - Billing and credits are unavailable.
- **Verification:** the Spec reviewer compared the base and head reducers and ran one scratch Playwright journey with temporary data. The primary agent reproduced the finding by driving both reducers with the same actions.
- **Claude review status: completed, changes requested.** There is a reproduced Spec finding, so PR #36 was **not** merged and its branch was kept.
- **Spec finding (reproduced, a regression from this PR):** on stopping, the `recorded` action stores the shown holder as the pre-fill already taken, so a later result giving that same Team is never offered. `dev` offers it.
- **Spec observation (read only):** `docs/first-selection.md` and `docs/design-notes.md` do not state what "different" means.
- **Standards:** no documented-standard violation. Judgement calls: `taken` no longer matches its name or comment; `App.tsx` runs the transition and `afterRecordedWinner` separately; the new journey repeats dialog setup.
- **Fixes:** none applied; awaiting the developer.

## PR #36 derived offer and re-review — 2026-11-28

[PR #36](https://github.com/thiagocamerato757/Nimbus/pull/36) to `dev`, commit [`fc79e2f`](https://github.com/thiagocamerato757/Nimbus/commit/fc79e2f); issue #14, items 27, 34 and 35 of [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Implementation:**
- Developer decision: remove the stored `taken` field and derive the offer, as in ADR 0008.
- Agents: the Claude Code primary agent only (Sonnet 5.5).
- Time: 03:16:00Z–03:19Z for the first pass; **pause** while the developer decided on the one failing old test; resumed 03:21:55Z.
- First attempt: **No.** One earlier unit test asserted the removed "no pre-fill" offer; it was replaced after the developer approved. Three browser journeys that waited on that offer were changed to wait on the timeline.
- Validation: `npm run test:unit` 21 passed; `npx playwright test` 26 passed; `uv run --frozen pytest -q tests` 293 passed; `npm run build`, `ruff check`, `mypy` and `git diff --check` passed. The two new sequence tests failed first.

**Re-review** (`sail-skills:code-review`, `origin/dev...fc79e2f`):
- Reviewers 03:24:59Z–03:28:18Z.
- Usage (session transcript): Standards 239,052 input, 172,211 cache read, 4,741 output; Spec 688,604 input, 590,136 cache read, 14,280 output; primary agent for implementation and review up to this record 5,036,300 input, 5,010,681 cache read, 19,784 output. Billing and credits are unavailable.
- Verification: the Spec reviewer delayed the winner response by 3 s in scratch Playwright journeys, against the PR and against `dev`. The primary agent re-read `App.tsx` `launchGame`.
- **Claude review status: completed, changes requested.** PR #36 was **not** merged, so PR #37 was not merged either.
- Spec findings, both reproduced, both needing a holder change while the winner request is in flight:
  1. The draft stops with no offer and no notice (the silence is new in this PR).
  2. The draft records the holder shown at the click, not the one now on screen (also on `dev`).
- Spec, read only: one design-notes sentence still speaks of the form "keeping" a pre-fill.
- Standards: no documented-standard violation; judgement calls on a double reducer run, the names `apply` and `latest`, an undated design-notes edit and repeated journey steps.
- Fixes: applied next, after the developer agreed; see below.

## PR #36 setup lock, final review and merge — 2026-11-28

[PR #36](https://github.com/thiagocamerato757/Nimbus/pull/36), commit [`a11d1b5`](https://github.com/thiagocamerato757/Nimbus/commit/a11d1b5), merged into `dev` as [`701c78d`](https://github.com/thiagocamerato757/Nimbus/commit/701c78d) at 03:41:19Z; branch deleted. Issue #14; remaining items in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35).

**Implementation:**
- The next-Game setup cannot be edited while a save runs.
- Agents: the Claude Code primary agent only (Sonnet 5.5).
- Time: 03:31:49Z–03:37:30Z. First attempt: **Yes**.
- Validation: the new journey failed first. `npx playwright test` 27 passed; `npm run test:unit` 21 passed; `uv run --frozen pytest -q tests` 293 passed; `npm run build` and `git diff --check` passed.

**Final review** (`sail-skills:code-review`, `origin/dev...a11d1b5`):
- Reviewers 03:37:46Z–03:40:57Z.
- Usage (session transcript): Standards 211,377 input, 131,107 cache read, 4,723 output; Spec 895,093 input, 800,030 cache read, 14,847 output; primary agent from 03:31:49Z to this record 3,165,301 input, 3,148,759 cache read, 8,363 output. Billing and credits are unavailable.
- Verification: the Spec reviewer ran scratch Playwright scripts with its own data, against the PR and against `dev`.
- **Claude review status: completed. No Spec finding caused or exposed by the PR**, so it was merged under the developer's stopping rule.
- Sent to #35: two reproduced behaviours unchanged from `dev` and outside the amendment's wording (the Replay setup and the winner dialog stay editable while saving), and the Standards judgement calls.

## Issue #15 implementation — 2026-11-28

[Remaining Pool and Available Now per Player (#15)](https://github.com/thiagocamerato757/Nimbus/issues/15), branch `feat/issues-15-17`; implemented and verified. Evidence publication and issue closure belong to the primary agent; this worker performed neither.

- **Agent:** Codex worker `/root/issue15` (Archimedes), session `01a222ca-c348-7aa0-971f-3eb365dfa016`; no child agents. Primary effort excluded.
- **Result:** pure Player pool derivation, derived per-Lineup Player API data, both UI counts and Character lists with profile Character Pool labels. BS-002/004 Engine/API examples run on LoL and synthetic six-player profiles. The per-Player Locked-never-Available property covers both duplicate settings and all five Fearless variants. User resolved mirroring across opposing Teams only: picks remove availability for the picking Team, bans for both, same-Team repeats still require Override, later-Game Fearless unchanged. Decision recorded in glossary, ADR 0016, spec/questions and acceptance examples. Observed Pools (#23), Disabled Characters (#16) and future same-Team duplicate support remain outside this issue.
- **Time (worker cutoff):** 15:34:07Z–15:49:37.934Z, 15m 30.93s elapsed; pause 15:40:25Z–15:44:33Z (4m 8s) awaiting the domain answer, leaving 11m 22.93s active elapsed. Primary reported resumption approximately 15:44:22Z; first resumed tool was 15:44:33Z, so the pause includes that small resumption interval. Later report/commit/final-response work is outside this cutoff.
- **Usage (worker-only cutoff, supersedes the earlier partial):** 4,548,352 input, including 4,465,152 cached input; 23,543 output, including 4,682 reasoning output; 0 cache-write input; 4,571,895 total. Source: fresh worker-session zero baseline to cumulative `token_count` at 15:49:20.212Z, counted once. Cached input is already in input and reasoning in output. Session creation was 15:34:03Z, four seconds before first-tool elapsed timing. Excludes subsequent closeout tokens; billing/credits/cost unavailable. Primary should replace this cutoff with the eventual final worker counter when totaling effort, never add them together.
- **First attempt / fixes:** expected red→green slices passed without an unplanned functional retry. Operational retries: absent standards file, sandbox GitHub failure, unavailable generic Python, sandbox TestClient hang; one unused import and one duplicate documentation heading corrected. Existing regression tests unchanged.
- **Validation:** full suites once at the end: **335 Python tests, 29 browser journeys and 21 frontend unit tests passed**; production build/TypeScript, mypy (11 source files), Ruff and whitespace checks passed. New engine module has 38 parametrized/property cases; new HTTP module 4 cases, browser module 2 journeys. Existing Starlette TestClient deprecation warning remains. Logs, command/timing manifest, scenarios, report and usage: `.scratch/issues-15-17/15-*`.
- **Claude review:** pending. Run `sail-skills:code-review` in Claude Code against `dev` or the final reviewed range before merging.

## Issue #16 implementation — 2026-11-28

[Disabled and Retired Characters (#16)](https://github.com/thiagocamerato757/Nimbus/issues/16), branch `feat/issues-15-17`; worker implementation complete. Primary owns evidence publication and issue closure. Dependency #15 completed in commit [`90a56fd`](https://github.com/thiagocamerato757/Nimbus/commit/90a56fd), with [published PASS evidence](https://github.com/thiagocamerato757/Nimbus/issues/15#issuecomment-7241799253).

- **Agent:** Codex worker `/root/issue16`, session `01a222db-bc0c-7ed2-be9a-8694db369459`, no child agents. Primary effort excluded.
- **Result:** Workspace Disabled List per Title, copied at Series creation; independently editable Series list; Disabled Characters excluded from Remaining/Available Now; Disabled ban/pick Game Rule uses existing Override. Catalog-only changes read live and checked without reloading rules; Retired Characters leave new-entry choices and remain in historical records/corrections. Schema 11 additive persistence with pre-migration backup. Preview remains #17.
- **Time (worker cutoff):** 15:52:39Z–2026-11-28T16:06:02.063620+00:00, 803.06s elapsed. No user-input pauses or handoffs; verification waits included. Session created 15:52:35Z, four seconds before first-tool timing. Closeout/commit/final-response work after cutoff excluded.
- **Usage (worker-only cutoff, supersedes earlier snapshots):** 6,103,929 input, including 6,007,296 cached; 22,131 output, including 4,148 reasoning; 0 cache-write; 6,126,060 total. Source: fresh worker zero baseline to latest cumulative thread counter at 2026-11-28T16:06:01.827Z, counted once. Cached input already belongs to input totals, reasoning to output. Billing/credits/cost unavailable. Primary should replace this cutoff with the final worker counter when totaling, never add snapshots.
- **First attempt / fixes:** No. Initial full Python had 345 PASS/1 FAIL: catalog hot reload revalidated malformed rule edits and broke running-Series isolation. Fixed by refreshing only catalog paths captured at startup; focused regression 48 PASS and full Python 346 PASS. Initial browser 28 PASS/1 FAIL exposed an existing Replay read-before-save race: an already-true no-locks assertion let it fetch `games[1]` before persistence. Added a wait for the existing persisted Replay timeline marker, retaining all assertions; focused case and full browser now pass. Operational retries: read-only default uv cache, sandbox TestClient limitation, one ineffective kill attempt, Ruff/import cleanup and mypy cause typing.
- **Validation:** **346 Python tests, 29 browser journeys, 21 frontend unit tests passed**; production build/TypeScript, mypy (11 files), Ruff and whitespace passed. New coverage: 6 engine cases across LoL/synthetic six-player and 5 API cases. Existing Starlette TestClient warning remains. Exact commands, UTC/exit/log manifests, failed trace/context, revised Gherkin, eight-attribute BDD gate, report and usage live in `.scratch/issues-15-17/16-*`; acceptance scenarios committed in `features/disabled-characters.feature`.
- **Claude review:** pending. Run `sail-skills:code-review` in Claude Code against `dev` or the final reviewed range before merging.

## Issue #17 implementation — 2026-11-28

[Rule Snapshot impact previews (#17)](https://github.com/thiagocamerato757/Nimbus/issues/17), branch `feat/issues-15-17`; worker implementation verified. Primary owns publication/closure. Dependency #16 commit [`f1c474e`](https://github.com/thiagocamerato757/Nimbus/commit/f1c474e), with [published PASS evidence](https://github.com/thiagocamerato757/Nimbus/issues/16#issuecomment-7241983897).

- **Agent:** Codex worker `/root/issue17` (Linnaeus), session `01a222e9-1ef0-7ea2-9e64-adea063c5872`; no child agents. Primary effort excluded.
- **Result:** pure rule proposal checks; version-preserving before/after HTTP preview; shared validation for explicit save and existing Disabled List API; UI preview/cancel/save for Fearless, RuleSettings, Draft Order, Disabled List and Series Format. Shows created/cleared Violations and per-Lineup Player Remaining changes with Team/Game/Player context, ended before/after and existing past-decision warning. Rejects incompatible recorded turns and format maxima below non-voided Game count. Profile order reload preserves snapshots. ADR0013 records the user's format amendment.
- **Time (worker cutoff):** 16:07:17Z–2026-11-28T16:19:14.005790+00:00, 717.01s elapsed. No user-input pauses or handoffs; verification waits included. Session created 16:07:13Z. Subsequent closeout/commit/final-response effort excluded.
- **Usage (worker-only cutoff, supersedes earlier snapshots):** 3,405,208 input, including 3,332,352 cached; 20,287 output, including 2,799 reasoning; 0 cache-write; 3,425,495 total. Source: fresh-worker zero baseline to cumulative counter at 2026-11-28T16:18:44.044Z, counted once. Cached input already belongs to input, reasoning to output. Billing cost/credits unavailable. Primary should replace this with the eventual final worker counter when totaling, never sum snapshots.
- **First attempt / fixes:** No. Engine expected-red ImportError preceded implementation; sandbox API red hung and was interrupted after implementation began, so no valid API expected-red observation exists. Later tests expanded coverage after initial slice; full test-first compliance is not claimed. Operational retries: unavailable generic Python, read-only default uv cache, sandbox TestClient hang, missing frontend translation keys, Ruff imports/unused fixtures. Two focused browser failures used an exact label locator for the multiple select; the observed accessible listbox role/name locator passed, with all assertions retained. UI corrected Remaining copy, added Team identification and explicit historical-vs-profile Draft Order choice. Production build repeated after those real UI changes; full Python/browser run once each.
- **Validation:** **367 Python tests, 30 browser journeys, 21 frontend unit tests passed**; production build/TypeScript, mypy (11 files), Ruff and whitespace passed. New coverage: 12 engine cases and 9 HTTP cases across LoL/synthetic six-player profiles, plus one browser journey. Existing TestClient warning remains. Exact command/UTC/exit/log manifest, negative browser trace, Gherkin/eight-attribute gate, report and usage: `.scratch/issues-15-17/17-*`. No PR created by worker.
- **Claude review:** pending. Run `sail-skills:code-review` in Claude Code against `dev` or the final reviewed range before merging.

## Issues #15–#17 sequential closeout — 2026-11-28

Completed on `feat/issues-15-17`, [draft PR #38](https://github.com/thiagocamerato757/Nimbus/pull/38) against `dev`. Primary Codex orchestrated three separate workers, published evidence and closed each issue before the next worker began. No review subagents were used. #15's original worker resumed before its first commit/evidence closeout after the developer resolved its domain question.

| Issue | Commit | Published evidence | Final verification |
| --- | --- | --- | --- |
| #15 — Player pools and mirroring | `90a56fd` | [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/15#issuecomment-7241799253) | 335 Python, 29 browser, 21 frontend unit tests; build/types/lint |
| #16 — Disabled/Retired Characters | `f1c474e` | [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/16#issuecomment-7241983897) | 346 Python, 29 browser, 21 frontend unit tests; build/types/lint |
| #17 — Settings impact preview and format amendment | `3bf9ada` | [Evidence](https://github.com/thiagocamerato757/Nimbus/issues/17#issuecomment-7242162041) | 367 Python, 30 browser, 21 frontend unit tests; build/types/lint |

Test counts are suite snapshots, never additive. Existing #15/#16/#17 worker entries retain their exact measurement cutoffs, commands, expected-red outcomes and unplanned fixes. **This aggregate supersedes their partial usage snapshots; do not add those snapshots again.**

- **Total task wall time:** first recorded primary command `2026-11-28T15:32:50Z` to `2026-11-28T16:21:18.162762+00:00`, **2908.16s (48.47 minutes)**, including domain-decision wait and handoffs. Worker #15 reports a 248-second domain-answer pause (15:40:25–15:44:33Z, snapshot-to-resumed-tool scope); no explicit user pause or additional worker pause was recorded. Worker-only elapsed intervals and total wall time have different scopes and must not be summed. Later closeout commit/push/final reply are outside this measured cutoff.
- **Usage source/scope:** latest cumulative `event_msg/token_count` from each listed implementation session's JSONL, read once, minus zero baseline for this fresh primary task and fresh worker sessions. Primary's first counter event is 15:32:54Z; worker counters start at session creation, slightly before first tool. Approval guardian sessions excluded. Repeated cumulative events are not summed. Cached input is already included in input, reasoning output already in output.

| Agent role | Session | Counter cutoff UTC | Input | Cached input (included) | Output | Reasoning output (included) | Total |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| primary | `01a222c7-4ee7-76d3-9874-0850097a9133` | 2026-11-28T16:20:42.269Z | 8,623,004 | 8,540,800 | 18,200 | 2,321 | 8,641,204 |
| /root/issue17 | `01a222e9-1ef0-7ea2-9e64-adea063c5872` | 2026-11-28T16:19:51.645Z | 3,902,869 | 3,826,688 | 22,848 | 2,982 | 3,925,717 |
| /root/issue15 | `01a222ca-c348-7aa0-971f-3eb365dfa016` | 2026-11-28T15:51:28.450Z | 5,224,250 | 5,138,688 | 28,694 | 5,139 | 5,252,944 |
| /root/issue16 | `01a222db-bc0c-7ed2-be9a-8694db369459` | 2026-11-28T16:06:29.539Z | 6,581,432 | 6,482,944 | 22,974 | 4,226 | 6,604,406 |

Measured total through those per-session cutoffs: **24,331,555 input**, including **23,989,120 cached**, **92,716 output**, **24,424,271 total**; cache-write input **0**. **Billing, cost, credits and remaining balance unavailable.** Local recovery measurement: `.scratch/issues-15-17/usage-total.json`; provider JSONL file pointers are recorded there. This measures token traffic, not billed spend or human effort.

**First-attempt outcome and fixes:** #15's expected TDD failures reached green, with sandbox/cache/tool retries. #16 needed a production fix to refresh catalog files without reparsing invalid edited rule files; unchanged BS-014 regression then passed. Its first browser full run exposed an existing Replay test read race; a persisted timeline marker now gates its existing assertions. #17 fixed missing translation keys/import hygiene and two focused browser locator failures; its interrupted API red run is explicitly not claimed as observed red-green. Primary retries: GitHub sandbox network failure, unavailable generic Python shim, one invalid `tail` inspection, and initial HTTPS push missing a Git credential helper; retry with authenticated `gh auth git-credential` succeeded. No assertion was weakened to claim success. Detailed negative evidence remains in the published packs.

**Claude review status: pending.** Before merging PR #38, run `sail-skills:code-review` in Claude Code against `dev` (or the corresponding PR range), and append its findings/status when available. No merge performed.

## Claude Code review of PR #38 — 2026-11-28

`sail-skills:code-review` ran on [PR #38](https://github.com/thiagocamerato757/Nimbus/pull/38) against `dev`. The PR had already been merged (`20f32fe`), so the range used is the pre-merge base: `7bb12d9...bcebc38`. This review is read-only.

- **Time:** 16:24:55Z to 16:28:24Z (about 3.5 min). The Standards reviewer took 76.5s and the Spec reviewer 136.5s, in parallel.
- **Usage (subagent notifications; total tokens only, with no input/output/cache split available):**
  - Standards reviewer: 66,168 tokens, 8 tool calls.
  - Spec reviewer: 100,666 tokens, 14 tool calls.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Verification:** the primary agent checked two findings in the code: `CreateSeries` has no `disabled_characters` field (`api.py:73`), and the bare `next(...)` in `propose_settings` (`engine.py:669`). No tests were run; this is a read-only review.
- **Claude review status: completed, after the merge. Follow-up recommended.**
- **Spec findings:** (1) a Series-specific Disabled List cannot be set at creation; it is only copied from the Workspace list (#16 AC). (2) `POST /api/series/{id}/disabled` saves without the preview (#17 AC; the UI does use the preview). (3) The Remaining Pool and Violation diff for the preview is computed in the client, not by the Series service. (4) Scope creep: bans of a Disabled Character are rejected (BS-015 only covers picks), and the meaning of `allow` in validation changed (recorded as an ADR-0016 amendment). (5) Retired Characters count as Remaining but are never Available Now. (6) `next(...)` without a default in `propose_settings` returns a 500 instead of a refusal. (7) The BS-002/BS-004 engine tests use a team id that doesn't own the turn.
- **Standards:** no documented-standard violation. Judgement calls: `api.py` re-reads `*.rules.yaml` by hand (duplicates `profiles.py`), and the multi-select and catalog-name lookup are repeated across the frontend. Also: the `seriesId` prop of `DisabledList` is unused, the rule-code list is kept in both `engine.py` and `App.tsx`, the preview diff in `SeriesSettings.tsx` is derived domain logic, and `create_app` keeps growing.
- **Fixes:** none applied; awaiting the developer.

## PR #38 review fixes and pre-merge review of PR #39 — 2026-11-28

Task: fix the six findings from the PR #38 review and apply the developer's two rule decisions, test first, in a new PR from `dev` ([PR #39](https://github.com/thiagocamerato757/Nimbus/pull/39), branch `fix/pr38-review`). Also record the remaining smells in [#35](https://github.com/thiagocamerato757/Nimbus/issues/35#issuecomment-7243015980). From now on, review runs **before** merging.

- **Roles:** the primary Claude Code agent wrote the tests and the fix. Two read-only subagents then ran the two-axis `code-review` on PR #39 before any merge.
- **Time:** from 17:00:11Z to this record (about 31 minutes). This includes three full Python runs (about 3–3.5 min each) and one full Playwright run (3.4 min). The reviewers ran in parallel from 17:26:52Z; Standards took 86.1s.
- **Usage:**
  - Standards reviewer: 82,078 tokens, 7 tool calls.
  - Spec reviewer: 99,491 tokens, 18 tool calls, 388.7s (it ran the full Python suite).
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Test first:**
  - The new engine and API tests failed before the change, for the expected reasons: the `StopIteration` from `engine.py:669`; the missing `settings_impact`, `SeriesPool` and `ImpactViolation`; Retired Characters still Remaining; Disabled bans rejected under allow/warn; `CreateSeries` refusing `disabled_characters` as an extra field; the `/series/{id}/disabled` endpoints still answering 200; no `impact` in the preview.
  - The new `disabled-lists.spec.ts` journey failed against the `dev` frontend (element not found) and passed with the change.
  - The override tests for allowed duplicates passed straight away. That confirms they were already overridable Game Rules; nothing changed there.
  - The rewritten BS-002/BS-004 engine tests also passed straight away, as expected for a test-only fix.
- **Unplanned fixes:**
  - The first version of the new duplicate and Retired engine tests was messy. It was rewritten around a new `next_entry` fixture before running.
  - Importing `hypothesis.settings` shadowed local names; it was renamed to `hypothesis_settings`.
  - The version-guard test used the removed endpoint to make its competing edit; it was pointed at `/settings` with the same assertions.
  - `git diff --check` flagged blank lines at the end of three docs; they were removed.
  - The first HTTPS push failed for lack of a Git credential helper. The retry with `gh auth git-credential` succeeded.
- **Validation:**
  - Python: 394 tests passed (baseline 367).
  - Playwright: 31 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy (strict), Ruff and `git diff --check` are clean.
- **Claude review of PR #39: completed before merge, changes requested. The stopping rule applies, so the PR is not merged and the branch is kept.**
  - **Standards:** no documented-standard violation.
    - Wording: CONTEXT.md says "retirement" instead of the glossary term "Retired Character", and the ADR 0013 amendment mixes two decisions under one heading.
    - Smells: the `banning_locked` reject/warn cascade is repeated for `wasted_ban` and `disabled_character`; `_series_remaining` repeats `derive_player_pool`'s set subtraction; the `owner` map is copied in three test fixtures; `before`/`after` views are still returned but unused by the UI.
    - Naming: `number`/`following` would read better as `game_number`/`next_game_number`.
    - Placement: `SeriesPool`/`RemainingChange` share fields, and `series_pools` defines "the Players of a Series" in the HTTP layer.
  - **Spec:**
    - (1) No test runs `settings_impact` for a Fearless change at either seam (BS-013 "proposes a different Fearless Variant"). The reviewer confirmed the behaviour with a scratch check.
    - (2) Under allow, a Team banning a Character twice, or banning one already picked, is still silent. ADR 0016 limits "same-Team repeats" to picks, which is an interpretation for the developer to confirm.
    - (3) Remaining is measured after every recorded Game, including the one in progress, and the Players are Lineup plus current Roster. Both are interpretations of "every Player".
    - (4) Unrequested changes: `DraftState.disabled_characters` became `unavailable` (API shape); `CharacterMultiSelect` fixes a #35 smell; the #35 note goes past the stated decision by also deriving the UI's overridable-rule list from the response.
- **Fixes after review:** none yet; awaiting the developer.

## PR #39 round two and its pre-merge review — 2026-11-28

Task: apply the developer's three decisions on the PR #39 review and add the missing BS-013 Fearless impact tests (commit `152d966`). Then review only this round (`38376e4...152d966`) under the same stopping rule.

- **Roles:** the primary Claude Code agent did the work; two read-only subagents reviewed this round's diff (Standards and Spec).
- **Time:**
  - From 17:37:50Z to this record (about 26 minutes), with two full Python runs (about 3–3.5 min each) and one full Playwright run (3.1 min).
  - The reviewers ran in parallel from 17:55:31Z: Standards took 89.2s, Spec 268.6s.
- **Usage:**
  - Standards reviewer: 70,786 tokens, 9 tool calls.
  - Spec reviewer: 71,952 tokens, 15 tool calls.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Test first:**
  - The new wasted-ban engine tests failed for the 12 newly covered cases: already banned, opponent's pick and Disabled, each under warn and reject, on both profiles.
  - The new Fearless `settings_impact` engine test failed, showing a current-Game pick changing Remaining.
  - The `retired_characters` and `disabled_characters` field assertions failed.
  - The API wasted-ban test failed with a 201 instead of a 409.
  - The API Fearless impact assertions passed straight away. This is coverage only: in that scenario both measures agree.
- **Pre-existing tests changed to follow the decisions:**
  - `test_bs009_duplicate_allow_creates_no_violation`: two consecutive bans under `allow` now need a `wasted_ban` Override.
  - `test_bs015_disabled_entry_needs_override`: a Disabled ban now gives `wasted_ban`.
  - `test_bs013_disabled_preview_shows_created_cleared_violations_and_remaining`: a recorded ban that becomes Disabled now gives `wasted_ban`.
  - Round one's `test_banning_a_disabled_character_follows_banning_locked` was deleted and replaced by `test_wasted_ban_engine.py`.
- **Unplanned fixes:**
  - The synthetic Draft Order has no ban after a pick, so the tests insert a late ban pair.
  - The stored-fingerprint test was made to compare against the old payload.
  - A blank line at the end of one test file was removed.
- **Validation:**
  - Python: 422 tests passed.
  - Playwright: 31 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy, Ruff and `git diff --check` are clean.
- **Claude review of round two: completed before merge, changes requested. The stopping rule applies, so the PR is not merged and the branch is kept.**
  - **Spec:**
    - (1) **Reproduced by the primary agent.** An Acknowledged `disabled_character` Violation on a Disabled ban, as PR #38 (already in `dev`) stores it, comes back as an **Open** `wasted_ban`. Nothing migrates it or says so.
    - (2) Coverage lost: the deleted round-one test was the only one checking that a Disabled **pick** stays `disabled_character` under warn and allow.
    - (3) Guessed precedence: with `same_character_twice: reject`, a repeated ban is never a wasted ban. A repeated ban of a Fearless-locked Character therefore loses the `wasted_ban` it used to get (overlaps BS-003). The decision did not settle this.
    - (4) `retired_characters` is an addition, but fits "the UI needs the reason".
    - Judged faithful: the current-Game Remaining with an empty Game 1 before any Game, and the mirroring exception for the banning Team's own pick.
  - **Standards:** no documented-standard violation.
    - Wording: "wasted ban" is used in CONTEXT.md but not defined there. "Remaining in the current Game" (ADR 0013, `settings_impact`) does not match the glossary's "for the rest of the Series".
    - Duplication: the Remaining exclusions are now written in two places (in `_base_state` and `derive_player_pool`), a regression from `_unavailable`, suggesting a `DraftState` method. The same-Game cause comprehension is repeated in `_fingerprint`.
    - Naming: `_used` returns what is unusable; `test_bs009_duplicate_allow_creates_no_violation` now asserts a Violation; `reason`/`REASONS` clash with the Override reason.
    - Unused for now: no frontend code reads `disabled_characters` or `retired_characters` yet.
- **Fixes after review:** none yet; awaiting the developer.

## PR #39 round three and its pre-merge review — 2026-11-28 to 2026-11-29

Task: apply the developer's decisions on round two (commit `0b3dea4`):

- migrate Disabled-ban Acknowledgements;
- give a repeated ban independent duplicate and wasted-ban Violations;
- restore the lost test;
- rename `_used`, the BS-009 test and the wasted-ban test's "reason";
- add one `DraftState` method for the Remaining exclusions;
- define "Wasted ban" in CONTEXT.md;
- add #35 item 19.

Then review only this round (`babdab9...0b3dea4`) under the same stopping rule.

- **Roles:** the primary Claude Code agent did the work; two read-only subagents reviewed the round.
- **Time:**
  - Work ran from 2026-11-28T18:06:54Z to the push at 18:18:12Z (about 11 min). This includes one full Python run (3.7 min) and one full Playwright run (2.6 min).
  - Both reviewers stopped early on an API rate limit (the 5-hour usage limit, HTTP 429), shortly after they started. **Pause:** they waited until the developer said "continue", then resumed at 2026-11-29T01:48:53Z. The pause is wall time with no work and is not counted as effort.
  - After the resume, Standards took 80.3s and Spec 189.3s, as reported at completion.
- **Usage:**
  - Standards reviewer: 67,379 tokens, 5 tool calls.
  - Spec reviewer: 72,996 tokens, 15 tool calls.
  - These counts were reported when each reviewer completed. Whether they include the segment before the failure is not stated.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Process note:** the primary agent answered the previous two turns in French, which no repository instruction asked for. `AGENTS.md` has no Language rule. Replies are now in Brazilian Portuguese, as the developer asked.
- **Test first:**
  - Independent Violations failed for the Fearless and Disabled causes on both profiles.
  - `migrate_disabled_ban_acknowledgements` and `DraftState.unavailable_for_series` were missing.
  - The schema-12 API test failed: the migrated ban was `wasted_ban` `open`.
  - The restored Disabled-pick test passed straight away. That is expected: it restores coverage, not behaviour.
- **Pre-existing tests changed:**
  - `test_bs009_duplicate_allow_creates_no_violation` was renamed only.
  - The schema-9 migration test's expected version went from 11 to 12.
  - Round two's "repeated ban is only a duplicate" test was replaced; decision 2 deliberately reverses it. Its no-other-cause case is kept.
- **Validation:**
  - Python: 435 tests passed.
  - Playwright: 31 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy, Ruff and `git diff --check` are clean.
- **Claude review of round three: completed before merge, changes requested. The stopping rule applies, so the PR is not merged and the branch is kept.**
  - **Spec** (it agreed that BS-010 and the ADR 0009 amendment do not contradict decision 2):
    - (1) **Reproduced by the primary agent.** The migration also acknowledges a stale legacy Acknowledgement. When the banned turn was later corrected to another Disabled Character, the old Acknowledgement (which no longer applied) is migrated with the current action's fingerprint and becomes acknowledged, carrying the earlier note.
    - (2) **Reproduced.** Under `reject` for duplicates, the `wasted_ban` fingerprint still includes the in-Game repeat. Correcting the earlier occurrence therefore reopens an acknowledged wasted ban whose Disabled cause did not change. The two rules are not fully independent.
    - (3) Found by reading the code: `create_replay` does not carry `migrated_from` into a Replay.
    - Notes: no API test covers independent Violations, and an Acknowledgement whose turn has no action stays unmigrated without a log entry.
  - **Standards:** no documented-standard violation.
    - CONTEXT.md: "for the rest of the Series" now names two sets, since the wasted-ban check leaves Retired Characters out while Remaining includes them. "Follows the banning setting" is not true for in-Game repeats under `reject`. The entry is in sentence case, unlike the other terms.
    - Duplication: the migration repeats `save_acknowledgements`, and its double `zip` works out again what changed.
    - The engine now holds schema-numbered migration logic.
    - `_base_state` builds `DraftState` in two phases.
    - Provenance fields are copied one by one from Acknowledgement to Violation (Data Clump).
    - The legacy fingerprint is built by hand in two tests, and imports inside test functions are inconsistent.
- **Fixes after review:** none yet; awaiting the developer.

## PR #39 round four and its pre-merge review — 2026-11-29

Task: apply the developer's decisions on round three (commit `70cf8c5`):

- the schema-12 migration migrates only matching Acknowledgements, keeps and logs non-matching ones and ones on turns with no action;
- a Violation's fingerprint holds exactly its causes (new ADR 0009 amendment), plus the reported correction case as a test;
- a Replay carries `migrated_from` with `carried_from`;
- an API test for independent Violations;
- glossary fixes (Wasted Ban in Title Case, causes for the rest of the Series kept apart from causes in this Game);
- an `AGENTS.md` Language rule.

Then review only this round (`810e1ad...70cf8c5`) under the same stopping rule.

- **Roles:** the primary Claude Code agent did the work; two read-only subagents reviewed the round.
- **Time:**
  - Work ran from 01:55:24Z to the push at 02:06:00Z (about 11 min). This includes one full Python run (3.4 min) and one full Playwright run (3.0 min).
  - The reviewers ran in parallel from 02:06:00Z: Standards took 148.8s, Spec 491.6s.
- **Usage:**
  - Standards reviewer: 75,501 tokens, 16 tool calls.
  - Spec reviewer: 91,503 tokens, 28 tool calls.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Test first:**
  - The exact-cause fingerprint tests under `reject` failed for both causes (Disabled and Fearless) on both profiles, as did the test for the banning Team's own pick under mirroring.
  - The matching-only migration test and the Replay provenance test failed, as did the API migration test (two log lines instead of three; the stale Acknowledgement was migrated) and the API independent-Violations test (the wasted ban reopened).
  - The `allow` variants of the fingerprint test passed straight away. That is expected: they guard that the in-Game causes stay in the fingerprint.
- **Changed tests:** only tests added earlier in this unmerged PR changed. The round-three migration engine test was replaced (it drops the "open before migration" check), and the API migration test was extended. No test that exists on `dev` was edited.
- **Self-audit before the review:** under `allow`, `duplicate_character`'s fingerprint includes the opponent's mirrored picks, which are not causes. This was disclosed to the developer and left unchanged, because fixing it changes stored fingerprints.
- **Validation:**
  - Python: 449 tests passed.
  - Playwright: 31 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy, Ruff and `git diff --check` are clean.
- **Claude review of round four: completed before merge, changes requested. The stopping rule applies, so the PR is not merged and the branch is kept.**
  - **Spec:**
    - (1) **Reproduced.** A `disabled_character` ban Acknowledgement whose ban was later corrected to a skip is kept without a report entry or a log line.
    - (2) **Reproduced.** Under Fearless Off (`lock_reach: none`), the earlier-Game part of the `wasted_ban` fingerprint still holds the opponent's earlier picks. Correcting one reopens an acknowledged Disabled ban, so the exact-cause rule is broken. There is no stored-data impact, since that rule never fired without a lock before this PR.
    - (3) Under `allow`, a Fearless-only `wasted_ban` Acknowledgement stored before #39 reopens, with no log, when the same Game also has an earlier ban or an opponent pick of that Character. It needs a decision: accept, document or migrate.
    - (4) The disclosed `duplicate_character` deviation under `allow` was confirmed. The ADR 0009 amendment states the rule as universal and names no exception.
    - (5) `mvp.md:1037` still lists the in-Game causes without the mirroring condition.
    - (6) The BS-011 Replay provenance chain is tested only at the engine seam.
  - **Standards:**
    - Documented conflicts: (1) the code breaks "every case is logged" (ADR 0016) for the skip case; (2) the ADR 0016 bullet list and `mvp.md:1037` contradict the glossary's mirroring condition; (3) the new `AGENTS.md` Language rule ("everything in the repository in English") conflicts with ADR 0024's pt-BR product content, so it needs an exception.
    - Smells:
      - the migration has two `self.active` token blocks;
      - the wasted-ban check and its fingerprint repeat the same in-Game predicate, which could drift apart;
      - the migration outcome literal is written twice, so it wants an alias;
      - the test helper `_entered` nearly copies `drafted` and adds a fourth `owner` map, and `_settings` hard-codes mirroring;
      - the names `_entered`, `_legacy` and `every`, more inline imports, and one test comment that is wrong for the Fearless case.
- **Fixes after review:** none yet; awaiting the developer.

## PR #39 round five and its pre-merge review — 2026-11-29

Task: apply the developer's decisions on round four (commit `155afdc`):

- one cause function per Game Rule (the Violation exists iff its causes are non-empty; the fingerprint hashes the same list);
- the policy that a rule change reopens Acknowledgements, logs each one and lists them once in the UI, never rewriting stored fingerprints;
- a skipped ban counts as `kept_not_matching`;
- the docs and list fixes, and the `AGENTS.md` exception for localized content;
- a BS-011 provenance API test;
- the remaining Standards judgement calls moved to #35 (items 20 to 26).

The stopping rule for this round: if no Spec finding is reproduced, merge.

- **Roles:** the primary Claude Code agent did the work; two read-only subagents reviewed the round.
- **Time:**
  - Work ran from 02:19:31Z to the push at 02:35:21Z (about 16 min). This includes one full Python run (3.8 min) and one full Playwright run (3.2 min).
  - The reviewers ran in parallel from 02:35:21Z: Standards took 198.9s, Spec 588.2s.
- **Usage:**
  - Standards reviewer: 90,149 tokens, 18 tool calls.
  - Spec reviewer: 116,806 tokens, 35 tool calls.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Test first:**
  - Eight engine cases failed before the change (four tests on both profiles): Fearless Off lock causes, the mirrored opponent pick as a duplicate cause, the missing `reopened_acknowledgements`, and the skip case.
  - The API tests failed: the reopen endpoint returned 404 and the schema was still 12.
  - The new `reopened.spec.ts` journey failed against the previous frontend (element not found) and passed with the change.
- **Unplanned fixes:**
  - A second engine-edit script stopped on a step the first script had already done; it was re-run without that step, and nothing was half-applied.
  - Ruff removed an unused `Literal` import and sorted imports.
  - A blank line at the end of a file was removed, and a dead retry branch in the new reopen test was removed.
- **Validation:**
  - Python: 459 tests passed.
  - Playwright: 32 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy, Ruff and `git diff --check` are clean.
- **Claude review of round five: completed before merge. A Spec finding was reproduced, so the stopping rule applies: the PR is not merged and the branch is kept.**
  - **Spec, REPRODUCED** by the reviewer over HTTP and by the primary agent at the engine. `reopened_acknowledgements` lists, as reopened by a rules update, any Open Violation that has a stored Acknowledgement on the same turn and rule. That includes Acknowledgements the analyst's own correction had already made stale. Example: an acknowledged Disabled pick of Ahri corrected to Annie; the `disabled_character` causes are the same in both rules versions. The log line and the UI hint ("A rules update changed what causes these Violations") are then false, and every later `RULES_VERSION` bump would sweep in all such Acknowledgements.
  - **The reviewer also confirmed** that:
    - every rule path goes through the per-rule cause functions, and `_locks` and the lock causes share `_creates_lock`;
    - a differential run of 4000 random Series against the previous engine showed identical Violations and notices, with fingerprints changing only for `duplicate_character` under `allow` and `wasted_ban` under Fearless Off (the two intended cases);
    - nothing stored is rewritten, each item is logged once, and the check waits when a profile fails to load.
  - **Spec observations:**
    - a Replay and its Voided source show identical "Game N · turn T" lines;
    - `README.md:316` still lists the in-Game causes without the mirroring condition;
    - the list surviving a restart until dismissed, and the logging of the skip case at the store seam, are untested;
    - the BS-011 API test runs on one profile only;
    - a test comment still says "(12: …)";
    - #35 credits this round with the double-`zip` fix, which was already in round four.
  - **Standards:**
    - Hard: the persisted `series_label` (" vs " joined in the engine) is shown as-is, skipping the existing `vs` translation key (ADR 0024).
    - Judgement calls:
      - `_duplicate_character_causes` repeats `_denies`, and the in-Game cause comprehension appears twice;
      - `reopened_acknowledgements` repeats `_violations`' loop, and the Acknowledgement lookup now appears three times;
      - Data Clumps in `game_id`/`game_number`/`turn_index`/`rule` and in the frontend `reason` union;
      - the startup reconciliation was added to `create_app`;
      - three more hand-built fingerprint hashes in tests (and the name `earlier_rule`);
      - a bold "Duplicate" in ADR 0009 reads like a glossary term;
      - `validate_action` ignores `catalog`.
- **Fixes after review:** none yet; awaiting the developer.

## PR #39 round six and its pre-merge review — 2026-11-29 to 2026-11-30

Task: apply the developer's decision on round five (commit `4103273`):

- after a rules update, summarize every Acknowledgement that no longer applies, naming its cause when known (correction, or rules update);
- dismissal memory keeps each item's Violation fingerprint, so an item returns only when that fingerprint changes;
- the "A vs B" label goes through the `vs` translation key, and Replay rows are labelled;
- `README.md` and a stale test comment fixed;
- a test that the list survives a restart, and the BS-011 API test on both profiles;
- judgement calls moved to #35 (items 27 to 33).

The stopping rule: if no Spec finding is reproduced, merge.

- **Roles:** the primary Claude Code agent did the work; two read-only subagents reviewed the round.
- **Time:**
  - Work began at 2026-11-29T02:49:54Z. The session was then interrupted, and the developer resumed it with "continue" on 2026-11-30; the exact resume time was not recorded.
  - The push was at 2026-11-30T13:38:46Z. The full Python run took 53.6s and the full Playwright run 1.2 min.
  - The reviewers ran in parallel from 13:38:46Z: Standards took 49.8s, Spec 200.2s.
  - Effort time for this round is not measurable, because of the unrecorded pause.
- **Usage:**
  - Standards reviewer: 57,925 tokens, 7 tool calls.
  - Spec reviewer: 89,723 tokens, 16 tool calls.
  - Primary agent: no counter is available in this session.
  - Billing and credits are unavailable.
- **Test first:**
  - The new engine test (causes and `rules_version`) failed on a missing import.
  - The new journey `lapsed.spec.ts` failed against the round-five frontend and passed with the change.
  - The API tests were written before the store and API changes and passed once those were done; their red run was not recorded separately.
- **Changed tests:** `test_reopened_api.py` was replaced by `test_lapsed_api.py`, and `reopened.spec.ts` by `lapsed.spec.ts`; both were added earlier in this PR. The reviewer noted one weaker check: no log line on the restart after dismissal. The BS-011 API test is now parametrized over both profiles, and the schema assertions moved to 14.
- **Validation:**
  - Python: 461 tests passed.
  - Playwright: 32 journeys passed.
  - Frontend: 21 unit tests passed, and the production build passed.
  - mypy, Ruff and `git diff --check` are clean.
- **Claude review of round six: completed before merge. Two Spec findings were reproduced, so the stopping rule applies: the PR is not merged and the branch is kept.**
  - **(1) REPRODUCED** by the reviewer over HTTP and re-run by the primary agent. A lapse caused by a Series settings amendment is labelled "rules update". The label comes only from `rules_version < RULES_VERSION`, and every Acknowledgement already stored defaults to version 1.
  - **(2) REPRODUCED.** Dismissal memory is keyed by Game, turn and rule, not by Acknowledgement. A newer Acknowledgement on the same turn and rule that stops applying, while its Violation's fingerprint equals the dismissed one, is never listed.
  - **The reviewer confirmed:** the undo of corrections and clears; that the list holds only Open Violations with an Acknowledgement on the same turn and rule; listing and logging once; persistence across restarts; `None` stored when the Violation is gone at dismissal; the `vs` label; the Replay label; and the README and ADR wording.
  - **Standards:** no documented-standard violation. Judgement calls:
    - the cause-to-text mapping is duplicated between the API log and the UI;
    - the cause literal has no named alias;
    - the `(game_id, turn_index, rule)` key is rebuilt in several places;
    - `dismiss_lapsed` reconciles fingerprints inside `create_app`;
    - `violation_fingerprint` is a Middle Man;
    - the helper name `bump` actually rewinds the rules version;
    - "lapsed" in code versus "no longer apply" in the docs, with neither in the glossary;
    - schema 13 creates a table that schema 14 drops.
- **Fixes after review:** none yet; awaiting the developer.
