# Plan: a way out whenever a learner is stuck

Goal: wherever a learner gets stuck in GitCraft, the app gives them a way out or a clear next step.

This file is the shared checklist for the scheduled runs (04:40 IST each day, 15–19 December 2026; five days is the most, not the target). Each run works through the unticked items in chunk order for as long as the usage guard allows, pushing after every finished chunk. When every item is ticked, the remaining runs stop at once. Items are ticked (`[x]`) only when they are built, tested and pushed, and each run adds a dated line under "Run log".

Found by the audit on 14 December 2026: 32 typical beginner commands were tried against the gateway; the ones listed in item 1 were refused.

## Chunk 1: commands and errors

- [x] **1. Refused common commands.** These are refused today with a generic "outside this prototype" message: `git add .`, `git add -A`, `git add --all`, `git commit -am "msg"`, `git commit -a -m "msg"`, `git checkout <branch>`, `git checkout -b <name>`, `git status -s`, `git log --graph`, `git reset --hard` (no revision), `git restore .`, `git merge --continue`, typos such as `git stauts`, and shell commands such as `ls`.
  - Accept the safe common forms as exact shapes in `Lab._arguments` / `Lab._wider` (gitcraft/engine.py): `add .`, `add -A`, `add --all`, `commit -am`/`-a -m` with a message, `checkout <branch>`, `checkout -b <name>`, `status -s`, `log --graph`, `merge --continue`. Keep the guarantees: never `-i`, `-c`, `--exec`, config or aliases; free text only after `-m`.
  - For anything still refused, return "Did you mean `<closest supported command>`?" (edit distance over supported verbs and forms) plus one line on why the original is unavailable. Show it in the UI with a button that puts the suggestion in the terminal (reuse `suggestCommand` in `gitcraft/web/js/panels.mjs`).
  - Add the newly accepted forms to `commandCatalog` (gitcraft/web/playground.mjs).
- [x] **3. Plain explanations for Git errors** that now fall to the generic "Git reported an error" message in `commandFeedback` (playground.mjs). Each gets a summary plus the next command:
  - pull, merge or `stash pop` refused because local changes would be overwritten → `git stash`, `git pull`, `git stash pop`, or commit first;
  - conflicts during rebase, cherry-pick, revert or `stash pop` → resolve, `git add`, then `--continue`, or `--abort`;
  - tag already exists → make a new version such as `v1.0.1`; never move a tag;
  - "not something we can merge" → check the name with `git branch`, or `git fetch origin` first;
  - pushing with nothing to push.

## Chunk 2: in-progress operations

- [x] **2. Mid-merge, rebase, cherry-pick or revert.**
  - `Lab.state()` reports whether "you" is in one of these: check `.git/MERGE_HEAD`, `rebase-merge` / `rebase-apply` (with step x of y), `CHERRY_PICK_HEAD` and `REVERT_HEAD`.
  - A persistent bar above the workspace says, for example, "Rebase in progress, step 1 of 2", with Continue and Abort buttons that put the right command in the terminal.
  - In `nextStep`, conflict guidance wins over the job path: when files have conflict markers or an operation is in progress inside a job, the guide shows how to finish or abort it instead of the next planned step.

## Chunk 3: after the last hint, and going off track

- [x] **4. "Still stuck?" after the last hint** (gitcraft/web/js/job.mjs) offers:
  - the full answer, behind a confirm, built from the job's path commands;
  - Undo last action;
  - Restart job;
  - Report a problem with this job: a link to `https://github.com/blakc-coffee/gitcraft/issues/new` with the title prefilled with the job number and title, and no personal data in the URL.
- [x] **5. Off-track detection.** When an outcome check that was passing turns failing after the learner's last action, show "Your last command undid: `<check label>`." with an Undo button.

## Chunk 4: recovery and what next

- [x] **6. After a server restart**, the Reconnect message that says the old session ended offers a button to reopen the job the learner was in, from the start.
- [x] **7. "Next" after finishing.** When a job is delivered, or the free-practice loop is complete, the guide shows "Next: LL-xx `<title>`" for the recommended next job: the same rule as the board (first unfinished job in level-then-number order, using saved progress).

## Chunk 5: buffer and full check

- [x] **8. Finish leftovers** from chunks 1–4.
- [x] **9. Full check.**
  - Click through LL-15, LL-16 and LL-17 in the browser on the live site.
  - Check every new piece of UI at 360, 768 and 1440 px.
  - Run a Lighthouse accessibility audit on the home page and the job board, and fix real problems.
  - Update README.md and docs/BUILD-LOG.md with what changed, reporting only what was measured.

## Rules for every run

- Read README.md, DESIGN.md and this file first. Claude writes the code; there are no TODOs or placeholders, no new dependencies and no build step.
- Add tests for every item: Python unittest in `tests/` (gateway forms, rejections that must stay rejected, suggestions, in-progress state, error cases) and node tests in `tests/*.mjs` for the playground.mjs logic.
- Run `node --test "tests/*.mjs"` and `python -S -m unittest discover -s tests`. The Python suite takes about 17 minutes locally, so run it in the background; CI runs it in about a minute.
- Bash heredocs turn `\n` inside Python source into real newlines: write helper scripts to files instead.
- Check new UI in the browser at 360, 768 and 1440 px: no horizontal overflow, tap targets at least 44 px, visible focus, no console errors. Use the existing tokens and styles (tokens.css, workshop.css).
- **Usage guard:** check plan usage at the start and after each item. If the 5-hour window is above 85% or the weekly limit is above 85%, stop starting new work. Finish or revert the item in progress so the tests pass, then commit, update this file and stop.
- **Pushing:** push one chunk at a time, not one big push at the end. When a chunk is finished and all local tests pass, commit (the message ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`), push with `git push origin m1-m5-build:main`, and confirm the GitHub Actions run passes with `gh run list`. If a test fails and cannot be fixed, do not push: commit locally and record the failure in the run log.
- No fabricated numbers anywhere.

## Run log
- 2026-12-15 (run 1): Chunk 1 built and pushed (commit dffc7be): gateway accepts the common forms, refused commands get "Did you mean `…`?" with a reason and a Put-in-terminal button, and commandFeedback explains overwritten local changes, paused conflicts, existing tags, unknown merge names and nothing-to-push. Local: node 48/48 pass, Python 117 tests OK (880 s); GitHub Actions run on dffc7be passed. Checked on the live site at 360, 768 and 1440 px: no horizontal overflow, button 44–50 px tall; at 360 and 768 px the button was below the visible part of the feedback box, fixed in aa4f862. The local preview server could not be started in this run (start was declined), so browser checks used the live site after each push.
- 2026-12-15 (run 1): Chunks 2, 3 and 4 built and pushed one at a time (8ddaefd, ace2fcf, then 64bedf6 with the phone fix aa4f862 and the chunk 1 tick). Local: node 56/56 pass, Python 121 tests OK (900 s); GitHub Actions passed on all three pushes. Checked on the live site at 360, 768 and 1440 px: the paused-merge bar (Continue/Abort fill the prompt; Abort ran and the bar went away), conflict-first guidance inside LL-02, the "Still stuck?" menu (report link carries only `LL-02 Fix the shop tagline: problem report`), and "Next: LL-01 …" after the free-practice loop, which opened LL-01. No horizontal overflow, every new target 44 px or taller, no app script errors. Not clicked live: the full-answer confirm, the off-track notice and the reopen-after-restart button (covered by node tests for their logic only). Found for item 8: after `git merge --abort` inside a job the guide still says "Fix the conflict", because path steps are ticked from past events; and the conflict feedback offers `--abort` as its only button.
- 2026-12-15 (run 1): Chunk 5 built and pushed (7386757, e08c749, 2a6ce73). Item 8: abort inside a job now rewinds the step guide, `git merge --continue` counts as committing the merge, `git checkout` counts as `git switch` on job paths (found live in LL-16), and conflict feedback no longer offers a one-click abort. Item 9: LL-15, LL-16 and LL-17 played to DELIVERED on the live site (a repeated `git tag v1.0` suggested `git tag v1.0.1`); Lighthouse accessibility 100 on the home page (desktop) and job board (mobile snapshot), 93 on the bench with three pre-existing failures (span aria-label, active file tab 4.42:1, line numbers 2.62:1), all fixed; README and docs/BUILD-LOG.md updated. Local: node 56/56, Python 124 tests OK. All stuck-help items are done; later scheduled runs have nothing left to do.
