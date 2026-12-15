# Incident drills: learning Git through realistic team problems

Status: design 30 November 2026; build progress is tracked by the checkboxes under "Build tasks" and in `docs/BUILD-LOG.md`. Assumes a hosted backend that runs real Git (see "Hosting prerequisites").

## Goal
Students meet the Git problems that happen on real teams: rejected pushes, conflicts, clean merges that break, lost work, force-push damage. They resolve these with real Git, then see what happened and why. No scores, no penalties, unlimited help.

## Council summary

### Alternatives
- **A. Incident drills.** Each scenario is a declarative spec: a starting repo, a bot teammate who acts on learner events, a realistic ticket, and checks on the real Git state that say whether the incident is resolved. Prior art: Killercoda/Katacoda (scenario plus verify script), Oh My Git!.
- **B. Simulated sprint.** A long-running project with a ticket board and several bots (Dohn Joe, Priya, a CI bot) committing on a timer. Conflicts arise naturally from overlapping tickets.
- **C. Real cohort.** Students paired in shared repos on the server or a real GitHub org; conflicts happen between people; an instructor dashboard watches.

### Critique
- **A:** can feel scripted; checks might reject a valid but different solution (rebase instead of merge); needs a spec format, trigger engine and checker.
- **B:** cannot guarantee a student hits the conflict they need; a timer-driven push while a beginner is still reading is frustrating; hard to define "done".
- **C:** needs peers online together; conflicts may never happen or happen too early; needs moderation; beginner pairs get stuck together.

Scores (1–5) are design judgements, not measurements.

| Criterion (weight) | A Drills | B Sprint | C Cohort |
|---|---|---|---|
| Every learner hits the target problem (30%) | 5 | 2 | 1 |
| Feels like real life (25%) | 3 | 5 | 5 |
| Outcome can be checked on the real repo (20%) | 5 | 2 | 2 |
| Build effort (15%) | 4 | 2 | 2 |
| Server cost and abuse risk (10%) | 4 | 3 | 2 |
| **Weighted total** | **4.25** | **2.95** | **2.60** |

**Decision:** A as the core, wrapped in B's team story (tickets, named teammates, a CI bot). C becomes an optional later mode.

## Design

```mermaid
flowchart LR
  L["Learner command<br>(whitelisted real git)"] --> E["Engine.command"]
  E -->|event| T["Trigger matcher"]
  T -->|fires| B["Bot teammates<br>(real git as Dohn Joe/Priya)"]
  B --> R[("Shared bare repo")]
  E --> R
  R --> V["Checks<br>(on repo state, not commands)"]
  V -->|resolved| D["Debrief: timeline of both<br>actors + before/after graph"]
  V -->|not yet| H["Hint ladder (3 levels)"]
```

1. **Ticket.** Each drill opens with a team-chat style task, for example: "Add Saturday hours to the footer before the release. FYI, Dohn Joe is redesigning the footer today." The learner knows a teammate exists but not when they will act.
2. **Triggers fire on learner events, not on a timer.** Example: after the learner's first local commit, Dohn Joe pushes to Shared. The interruption arrives at the worst moment without timing pressure.
3. **Bots run real Git** in their own clones on the server, so learners see genuine `! [rejected] (fetch first)` messages and genuine conflict markers.
4. **Conflicts are resolved in the editor.** Learners edit `<<<<<<<` / `=======` / `>>>>>>>` by hand. A one-click "accept theirs/ours" is only the last hint level.
5. **Checks test outcomes, never the command sequence.** Merge, rebase and cherry-pick all pass. A drill is resolved when:
   - Shared's `main` contains both intentions (the learner's change and the teammate's);
   - no conflict markers remain in tracked files;
   - every bot commit is still reachable from Shared's `main` (catches a force-push that wiped someone's work);
   - the project's own check passes.
6. **Debrief.** Side-by-side timeline of the learner's and the bots' commands, plus the commit graph before and after (Blueprint state map). This is where the learning is consolidated.
7. **No scores**, consistent with the original product brief (docs/archive/PRODUCT.md): unlimited hints, reset available, checks report what is true rather than a grade.

## Drill ladder

| # | Incident | What it teaches |
|---|---|---|
| 1 | Push rejected because Dohn Joe pushed first | fetch, merge, push |
| 2 | Same line edited by both people | reading and resolving conflict markers |
| 3 | Both changed the same CSS colour; ticket says "keep the brand colour" | resolving means deciding, not deleting |
| 4 | Dohn Joe deleted the section you edited | delete/modify conflicts |
| 5 | Merges cleanly but breaks: Dohn Joe renamed a CSS class you still use | conflict-free is not correct; the CI bot catches it |
| 6 | Committed on `main` instead of a branch | branch + reset to move the commit |
| 7 | `reset --hard` destroyed work | recovery with `reflog` |
| 8 | Team requires linear history | rebase, conflict mid-rebase, `--continue` / `--abort` |
| 9 | A bot force-pushed and wiped your commit | recovery from your clone; `--force-with-lease` vs `--force` |
| 10 | Fake API key committed (`sk-test-FAKE…`) | amend before pushing vs "after pushing, rotate the key" |
| 11 | Final: real GitHub repo where an Actions bot opens a conflicting PR | applying the skill in a real setting |

## Components (Python standard library, no new dependencies)
- **Scenario spec (JSON):** `id`, `skills`, `seed` (base repo, branches, per-actor state), `team` (bots and identities), `triggers` (`on` learner event → bot git actions), `ticket`, `checks`, `hints` (3 levels), `debrief` notes.
- **Trigger matcher:** hooks into `Lab.command()` after each learner command; matches events such as `commit`, `push`, `first_save`, `idle_after_commit`.
- **Checker:** Git query commands (`merge-base --is-ancestor`, `cat-file`, `grep` for conflict markers) plus a server-owned project check script that reads files and never executes learner code.
- **Wider command whitelist:** pull, stash, reflog, `reset --soft/--hard <ref>`, rebase (`--continue`/`--abort`), cherry-pick, revert, `push --force-with-lease` and `--force`. Still exact allowed shapes; never `-i`, `--exec`/`-x`, `config`, `-c`, or alias definitions.
- **Debrief view:** merged event log of all actors with graph snapshots before the trigger and after resolution.

## Hosting prerequisites
Current `server.py` serves one global lab and only trusts `127.0.0.1`/`localhost`. Before hosting:
1. One lab per session, closed after ~30 minutes idle, with a cap on concurrent labs.
2. Random session ID in an `HttpOnly; Secure; SameSite=Strict` cookie instead of the GET-issued `X-Gitcraft-Token`.
3. `valid_host()` and the Origin check accept the hosted domain.
4. Limits: commits per session, requests per IP, total disk.
5. Container: `python:3.12-slim` + `git`, non-root user, labs on `tmpfs`, no outbound network, Git kept updated.
6. TLS through a reverse proxy (for example Caddy).

## Milestones
1. Scenario spec + triggers + checks, with drills 1, 2 and 5.
2. Debrief timeline + hint ladder.
3. Observe 5 learners before writing more drills.
4. Wider whitelist + drills 6–10.
5. Real-GitHub transfer (drill 11).

## Top risks
1. **Wider whitelist increases attack surface** (`rebase --exec`, `-i`). Exact command shapes only, fuzz-test the parser with random and malformed input, non-root container with no network.
2. **Drills feel artificial or learners get stuck.** Realistic ticket text, event triggers instead of timers, 3-level hints, "show me what Dohn Joe did", debrief.
3. **Checks reject valid solutions.** Check outcomes only (content, reachability, project check). Test each drill against at least two valid solution paths.

## Standard practice
- **GitHub Skills** (real repos + Actions bots that respond to learner actions) is the main standard for real-world Git practice. Wrong as the core here: it needs a GitHub account and each step waits on an Actions run. Used as drill 11.
- **Learn Git Branching** is simulated and strong on visuals, but has no real file conflicts.
- **Verify scripts on real state** (Killercoda) is the standard way to check outcomes, and the pattern used here.

No learner efficacy has been established for this design. Milestone 3 is the first evidence point.

---

# Final plan (2 December 2026)

Supersedes the drill ladder and milestones above where they differ.

## Research that shaped it
- **Undo is the most-asked Git need.** "How do I undo the most recent local commit" is among the most-viewed Stack Overflow questions, and several other top-voted Git questions are about undoing `git add`, pull vs fetch and renaming branches ([Stack Overflow top Git questions](https://dev.to/stackoverflow/select-post-from-stack-overflow-questions-where-topic-git-order-by-votes-desc-id1); [GitHub: how to undo almost anything](https://github.blog/open-source/git/how-to-undo-almost-anything-with-git/)). So recovery incidents get equal weight with conflicts.
- **Merge conflicts are common and often involve more than two people.** Research cited by Nelson et al. puts conflicts at about 19% of merges in open-source projects. Same-line edits are a large share, and in most conflicting merges more than two developers are involved. Postponing a conflict slows the whole team ([Nelson et al. 2019](https://web.engr.oregonstate.edu/~sarmaa/wp-content/uploads/2020/08/Nelson2019_Article_TheLife-cycleOfMergeConflictsP.pdf); [Vale et al.](https://www.se.cs.uni-saarland.de/publications/docs/VHF+22.pdf)). So incidents include a three-person conflict and a "stale branch" that got worse by waiting.
- **Git merges some breaking changes silently.** When two branches edit different lines in semantically conflicting ways, `git merge` applies both without reporting a conflict ([Vale et al.](https://www.se.cs.uni-saarland.de/publications/docs/VHF+22.pdf)). So the CI bot and a "merged cleanly but broke" incident stay.
- **Existing practice collections** ([Git katas](https://github.com/praqma-training/gitkatas), [When Git Attacks](https://github.com/steveperkins/when-git-attacks), [Microsoft Learn conflict exercise](https://learn.microsoft.com/en-us/training/modules/branch-merge-git/4-exercise-resolve-merge-conflicts)) are mostly isolated setup-script exercises with instructions. GitCraft differs by giving no recipe: a teammate causes the problem in a running project, and checks read the real repo state.

## Not a course: the team inbox
- The learner **joins the Little Leaf Books team**: You, Dohn Joe (designer), Priya (developer) and a CI bot.
- The home screen is a **team inbox** of tickets and messages, not a lesson list. Tickets are ordinary work ("Add Saturday hours", "Update the reading list"). Incidents happen *while doing that work*, because a teammate acts at the worst moment.
- **No order is enforced, but a path is suggested.** Any ticket can be picked. The board groups jobs into Starter, Core and Advanced levels and highlights the first unfinished job in that order as "Recommended next". Each ticket card shows which Git areas it may touch (undo, conflict, sharing, history) so learners can choose. A few tickets are marked "good first ticket".
- **No instructions on how to fix.** The ticket states the outcome the team needs. A **field guide** (the existing Commands reference) and the 3-level hint ladder are available on request.
- **Resolution = repo state is correct**, then a short **post-incident review** (debrief). No scores, no streaks, no timers.

## Final incident set (17)

| # | Ticket the learner sees | What actually happens | Real-life skill |
|---|---|---|---|
| 1 | Add Saturday hours to README | Dohn Joe pushed first; your push is rejected | fetch vs pull, merge, push |
| 2 | Fix the shop tagline | Dohn Joe edited the same line | resolve conflict markers |
| 3 | Make the header match the brand colour | Dohn Joe changed the same CSS value to something else | resolving is a decision, read the ticket |
| 4 | Update the "On our shelf" list | Priya deleted that section in a refactor | delete/modify conflict |
| 5 | Rename the intro class | Merges cleanly; CI bot reports the page is broken | semantic conflict, check before pushing |
| 6 | Three people, one footer | Dohn Joe and Priya both pushed footer changes before you | multi-person conflict, merge order |
| 7 | Quick typo fix | You "accidentally" committed the wrong file (scenario seeds it) | undo last local commit (`reset --soft`), unstage |
| 8 | Start the events page | Your commit landed on `main`, not a branch | move a commit to a new branch |
| 9 | Clean up drafts | A `reset --hard` wipes an hour of work | `reflog` recovery |
| 10 | Revert last week's banner | The bad commit is already on Shared | `revert` (not reset) for shared history |
| 11 | Long-running feature branch | `main` moved 6 commits while you worked | update a stale branch (merge or rebase) |
| 12 | Team asks for linear history | Rebase stops mid-way with a conflict | `rebase --continue` / `--abort` |
| 13 | "Who deleted my commit?" | Priya force-pushed over your work | recover from your clone; `--force-with-lease` |
| 14 | Add the payment test key to config | A fake key (`sk-test-FAKE…`) gets committed | amend before push; after push, rotate (explained, not executed) |
| 15 | Pull in the middle of a redesign | `git pull` refuses: your uncommitted edits touch the file Priya changed | `stash`, pull, `stash pop` |
| 16 | Ship one fix from an unfinished branch | The fix is one commit inside an unready branch | `cherry-pick` one commit |
| 17 | Tag the launch release | Your copy is one commit behind Shared | pull first, `tag`, push the tag by name |

Transfer task (later, outside the core): a real GitHub repo where an Actions bot opens a conflicting PR.

## Screens
1. **Team inbox:** ticket cards, teammate messages, "good first ticket" markers, resolved tickets with links to their review.
2. **Workspace:** ticket and team chat on the left, file editor in the middle, native-Git terminal on the right, and a **live state map** (Working / Staged / Commits for You, plus Shared and Dohn Joe/Priya) that highlights what the last command changed.
3. **Post-incident review:** two-lane timeline (you vs teammates), before/after commit graph, the outcome checks, and one "what would have prevented this" note.
4. **Field guide:** the existing command reference, restyled in Blueprint.
5. **Landing page:** the locked Blueprint concept.

## Build tasks

### M0. Foundation
- [x] Split `gitcraft/web/app.js` into ES modules by feature (`js/`: store, api, panels, editor, terminal, workspace, reference; `app.js` routes); format `index.html`. Inbox, state map and review modules arrive with M3.
- [x] Workshop design tokens in one stylesheet shared by all screens (see DESIGN.md, "Theme locked: Workshop").
- [x] Ship the Workshop landing page in place of the charcoal/amber one.

### M1. Hosted multi-user backend
- [x] One lab per session (session ID → `Lab`), idle expiry, concurrent cap.
- [x] `HttpOnly; Secure; SameSite=Strict` session cookie replaces the GET-issued token.
- [x] Configurable allowed host/origin.
- [x] Limits: commits per session, requests per IP, disk.
- [x] Dockerfile (non-root, `tmpfs` labs, no outbound network) + Caddy config.

### M2. Incident engine
- [x] Scenario spec (JSON) loader and validator.
- [x] Team of bot actors with their own clones (Dohn Joe, Priya) and the CI bot.
- [x] Event emitter in `Lab.command()` and `Lab.edit()`; trigger matcher.
- [x] Outcome checker (content contains, no conflict markers, commit reachable from Shared `main`, project check passes).
- [x] Event log for the review timeline.
- [x] Incidents 1, 2, 5 as the first three specs; each tested against two valid solution paths.

### M3. Screens
- [x] Team inbox.
- [x] Workspace with ticket/chat panel and live state map.
- [x] Post-incident review.
- [x] Hint ladder (3 levels) per incident.

### M4. Learner test
- [ ] Observe 5 learners on incidents 1, 2, 5; record where they get stuck. No new incidents until this is done.

### M5. Wider command set and remaining incidents
- [x] Whitelist: pull, stash, reflog, `reset --soft/--hard <ref>`, revert, cherry-pick, rebase (`--continue`/`--abort`), `push --force-with-lease`/`--force`, `branch -m`. Fuzz-test the parser.
- [x] Incidents 3, 4, 6–14 (each tested on two valid paths plus a wrong path where one exists).

### M6. Transfer
- [ ] Real GitHub repo + Actions bot that opens a conflicting PR. Kit ready in `transfer/` (tested locally); not yet run on GitHub.
