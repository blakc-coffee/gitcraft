# GitCraft

**Learn Git by doing the work.**

GitCraft is a browser workshop for Git. You edit a small bookshop website, run real Git commands against real repositories, and take jobs from a crew of teammates who push, edit the same lines and break things at the worst moment. A step guide always tells you the next move, so you never have to wonder what to do.

**Live:** [gitcraft-6i5w.onrender.com](https://gitcraft-6i5w.onrender.com) (free hosting: the first visit after 15 idle minutes waits while the server wakes up).

![GitCraft landing page in the Workshop theme: the headline “Learn Git by doing the work.” beside an example task card, a Git terminal and a tip.](docs/screenshots/landing.png)

[Start](#start) · [Step guide](#the-step-guide) · [Jobs](#take-a-job) · [Workspace](#the-workspace) · [Your progress](#your-progress) · [Run it yourself](#run-it-yourself) · [Hosting](#hosting) · [Limits](#limits) · [Development](#development)

## Start

1. Open the site and choose **Open playground**, or **Job board** to start with a job.
2. On your first visit a short **tour** dims the page and spotlights one part at a time: the step guide, your job, the three copies, the editor, the terminal, Help and Undo. Each step says what that part does. Use **Next**, **Back** or **Skip tour**; the arrow keys and Escape work too.
3. After the tour, follow the yellow **step guide** above the workspace. It names the step you are on and the next Git command.
4. Click **Put in terminal**, check the command, then press Enter. The guide moves on as you go. **All steps** shows the whole loop.

To see the tour again, open **Help** in the sidebar and choose **Take the tour**.

Nothing to install. Every command runs native Git on a practice copy of **Little Leaf Books**, a fictional bookshop project. Your own computer and accounts are never touched.

## The step guide

![Workspace with the step guide open: Step 1 of 5, Pick a small change, with a Put in terminal button and the five steps listed below.](docs/screenshots/step-guide.jpg)

Every change in Git follows the same loop. The guide shows it as five steps and works out where you are from the repository itself:

| Step | What you do | Typical command |
| --- | --- | --- |
| 1. Read the task | Read the job ticket, or pick a small change in the playground | `git status` |
| 2. Change a file and save it | Edit in the editor, press **Save file** (or Ctrl+S) | – |
| 3. Stage the change | Choose what goes into the next commit | `git add README.md` |
| 4. Commit it | Record the staged change in your history | `git commit -m "Describe your change"` |
| 5. Share it | Send your commits to Shared, or combine with what teammates pushed | `git push`, `git fetch origin`, `git merge origin/main` |

It also spots the moments beginners get stuck on: an unsaved edit ("Save your edit"), a merge conflict ("delete every <<<<<<<, ======= and >>>>>>> marker line"), commits fetched but not merged, and a rejected push. **Put in terminal** fills the command box but never runs anything; you press Enter. For a commit it selects the message text so you can type over it.

The full step list opens by itself on your first visit. After that the guide stays as one line, and **All steps** opens the list. It describes the next Git move only. The fix for a particular job is left to you, and to that job's hints.

## Take a job

Open **Job board**. Each job is a ticket from the Little Leaf Books crew: **Dohn Joe** (design), **Priya** (development) and a **CI bot** that checks the page on Shared after every push. While you work, a teammate acts at the worst moment. They act when you do something (commit, push, merge), never on a timer.

The 14 jobs cover rejected pushes, same-line and delete/edit conflicts, a three-person conflict, a clean merge that breaks the page, a wrong file in a commit, a commit on the wrong branch, work lost to `reset --hard`, reverting a shared commit, a stale branch, a linear-history rebase, a teammate's force-push, and a secret committed by mistake. Filter them by **Good first**, **Conflicts**, **Undo** or **Sharing**.

Inside a job, the panel on the left shows:

- the ticket and its **Done when Shared main has** checklist, which updates live;
- a **state map** of your working files, staging area, commits, Shared and each teammate's copy, with the rows your last action changed highlighted;
- **crew chat**, where teammates say what they just did;
- **hints**, one at a time and only when you ask. The server sends a hint only after you press the button.

A job is delivered when Shared main has everyone's work, no conflict markers and a passing CI page check, however you got there. **Job report** then shows the timeline and what would have prevented the problem. **Restart job** resets the job; **Free practice** returns to the playground.

## The workspace

![Workspace with bookshop notes and native Git output.](gitcraft/web/assets/workspace.jpg)

| Control | What it does |
| --- | --- |
| **Your workspace / Dohn Joe's workspace / Shared** | Switches between two independent copies and the shared repository between them. Switching never fetches or merges. In the playground you control both people. |
| **File tabs + Save file** | Opens `index.html`, `styles.css` or `README.md`. Saving writes the working file; it does not stage or commit. Unsaved text is kept as a browser draft. |
| **Preview site** | Shows the saved website and updates after each save. |
| **Compare versions** | Shows the working file, the staged content and the last commit side by side. |
| **Git terminal** | Type a command and press Enter. Up/Down recalls earlier commands. Under the output, a plain-language note explains what changed and what to check next. |
| **Files, History, Compare** | File states with staging helpers; the real commit graph (with a text view); where a branch has reached in each copy. Reading them runs no commands. |
| **Help** (sidebar) | **Take the tour** again, explanations, ideas to explore and **Reset this playground**. |
| **New branch / Share work** | Compose a command into the terminal; you still run it. |
| **Undo action** | Restores the whole playground to before its last action, including the other copy and Shared. A playground feature, not a Git command. |
| **Commands** (top bar) | Searchable reference for 22 commands, each with when to use it, what changes, what stays and examples. **Put in terminal** fills the prompt. `init` and `clone` are reference only, because the practice repositories already exist. |

**Recover from mistakes:** start with `git status`. `git restore --staged <file>` unstages a file and keeps your edits; `git restore <file>` discards unstaged edits; **Undo action** steps back one action. If a request times out, GitCraft says the command may have run and offers **Reconnect** to read the real state. It never retries a command for you.

## Your progress

Delivered jobs are saved **in your browser** (localStorage), with the date and the fewest hints you used. They show as **DONE** on the job board, and **Your progress** counts them, for example "3 of 14 jobs delivered". The record survives the server sleeping or restarting.

There are no accounts, and nothing about you is sent anywhere. Clearing site data, a private window or another device starts fresh. **Clear saved progress** on the job board removes the record, which is useful on a shared computer. The repositories themselves are temporary: an unfinished job is lost when the server sleeps or restarts.

## Run it yourself

You need **Python 3.10+**, **Git** and a modern browser. There is no build step and nothing to install.

```sh
git clone https://github.com/blakc-coffee/gitcraft.git
cd gitcraft
python -S -m gitcraft.server
```

Open **[http://127.0.0.1:8765/](http://127.0.0.1:8765/)**. If the port is busy, add `--port 8766`. On Windows, `py -3` can replace `python`. Stop the server with Ctrl+C; that removes its practice repositories.

## Hosting

The live site runs on **Render's free plan** from `render.yaml` (one Docker web service). Render builds the `Dockerfile`, provides HTTPS, and sets `PORT` and `RENDER_EXTERNAL_URL`; the server reads both, so it needs no other configuration. Every push to `main` redeploys.

What the free plan means: the service sleeps after 15 idle minutes, and the next visit waits while it wakes. Sleeping or restarting wipes every practice lab, but not saved progress (see above). Sessions live in one process, so keep it to one instance. `GITCRAFT_MAX_SESSIONS=20` is a cautious starting value, not a measured limit.

To host it elsewhere, run in hosted mode with the public address:

```sh
python -S -m gitcraft.server --bind 0.0.0.0 --origin https://gitcraft.example.com --trust-proxy
```

| Option (env var) | Effect | Default |
| --- | --- | --- |
| `--origin` (`GITCRAFT_ORIGINS`, or Render's `RENDER_EXTERNAL_URL`) | Extra Host/Origin accepted besides loopback | none |
| `--bind` (`GITCRAFT_BIND`) | Listen address | `127.0.0.1` |
| `--port` (`GITCRAFT_PORT`, or the platform's `PORT`) | Listen port | `8765` |
| `--trust-proxy` (`GITCRAFT_TRUST_PROXY=1`) | Rate-limit by the last `X-Forwarded-For` address | off |
| `--idle-minutes` | Remove a session's labs after this idle time | never locally, 30 with `--origin` |
| `--max-sessions` (`GITCRAFT_MAX_SESSIONS`) | Concurrent sessions | 50 |
| `--labs-dir` (`GITCRAFT_LABS_DIR`) | Parent folder for lab repositories | system temp |

Each browser gets its own labs through a random session cookie (`HttpOnly; SameSite=Strict`, plus `Secure` over HTTPS). Requests from other sites are refused. Fixed limits in `server.Limits`: 400 commit/merge commands per lab, 240 requests per minute per client address, 512 MB for all labs and 32 MB per lab. The `Dockerfile` runs as a non-root user with labs on `tmpfs`, and its header shows hardened `docker run` flags. `Caddyfile` is an example TLS proxy for a self-managed server. The app needs no outbound network.

## Limits

- Three project files of up to 8 KB each; up to 12 branches per workspace and 60 visible commits.
- The terminal accepts an exact set of Git command shapes: inspection, staging, commits (including `--amend`), branches, fetch, merge, pull (including `--rebase`), push (including `--force-with-lease`), stash, reflog, reset, revert, cherry-pick and non-interactive rebase. It is not a general shell. Interactive rebase, `--exec`, `-c`, `config` and aliases are always refused, and a fuzz test (`tests/test_parser_fuzz.py`) checks this.
- `origin` is the local Shared repository, not GitHub. There are no accounts, external remotes or live multiplayer between learners.
- Installing Git, using a real terminal and GitHub pull requests happen outside the app. [`docs/TRANSFER-TASK.md`](docs/TRANSFER-TASK.md) and the optional GitHub template in [`transfer/`](transfer/TICKET.md) (an Actions bot opens a conflicting pull request) cover that step.
- Learning outcomes have not been measured in a learner study yet.

## Development

The server uses only Python's standard library. The frontend is plain HTML, CSS and JavaScript modules with no build step and no framework. Colours and type come from the Workshop design tokens in `gitcraft/web/tokens.css` (see [DESIGN.md](DESIGN.md)).

| Location | Purpose |
| --- | --- |
| `gitcraft/engine.py` | Disposable repositories, bounded native Git commands, state inspection and Undo. |
| `gitcraft/incidents.py`, `gitcraft/scenarios/*.json`, `scripts/write_scenarios.py` | Jobs: JSON ticket specs, bot teammates acting with real Git in their own clones, the CI page check, outcome checks, server-held hints and the job report. |
| `gitcraft/server.py` | HTTP API, per-session labs, hosting limits and static file serving. |
| `gitcraft/web/app.js` | Routes between Home, Job board, Workspace, Job report and Commands. |
| `gitcraft/web/playground.mjs` | Pure logic: file states, command feedback, the command catalogue and the step guide (`nextStep`). |
| `gitcraft/web/js/*.mjs` | One module per feature: store, api, panels, editor, terminal, workspace, reference, board, job, report, progress (browser-saved progress), guide (step guide) and tour (first-visit spotlight tour). |
| `Dockerfile`, `render.yaml`, `Caddyfile` | Container image, Render Blueprint and an example TLS proxy. |
| `tests/` | Python checks with native Git, and Node checks for the frontend logic. |

Run the checks (Git must be on PATH):

```sh
python -S -m unittest discover -s tests -v
node --test "tests/*.mjs"
```

More detail: [build log](docs/BUILD-LOG.md), [jobs design](docs/INCIDENT-DRILLS.md), [performance](docs/PERFORMANCE.md), [product](PRODUCT.md), [design](DESIGN.md) and [research](docs/product-intelligence/README.md).
