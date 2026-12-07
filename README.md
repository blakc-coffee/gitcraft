# GitCraft

**Make Git make sense.**

Edit a small bookshop website, run real Git commands, and explore separate copies of the same project. GitCraft is an interactive playground: you choose what to change, when to commit, and what to share. There are no required lessons, scores, or penalties for asking for help.

![GitCraft landing page in the Workshop theme: the headline “Learn Git by doing the work.” beside an example task card, a Git terminal and a tip.](docs/screenshots/landing.png)

*Home explains the playground. Open playground takes you into the real Git workspace.*

[Get started](#get-started) · [Your first commit](#make-your-first-commit) · [Collaboration](#try-collaboration) · [Help](#find-help-and-recover-from-mistakes) · [Limits](#current-limits)

## What you can do

- **Explore a real Git workspace:** edit the bookshop files, inspect diffs, stage chosen content, and create commits.
- **See the different versions:** compare your working file, staging area, and last commit without changing them.
- **Understand collaboration:** switch between Your workspace, Dohn Joe's independent copy, and Shared to explore push, fetch, merge, and conflicts.
- **Get help without handing over control:** command examples and branch/sharing helpers fill the terminal; you still execute the command.
- **Recover and keep exploring:** use one-step playground Undo, reconnect after an uncertain response, and inspect the actual repository state.

This version runs locally. **Try a first change** is an optional goal inside Help; it is not an automatic guided tour. The command field runs a supported subset of Git, not a Windows Terminal or PowerShell session.

## Get started

You need **Python 3.10+**, **Git**, and a modern browser. Python and Git must be available on your PATH. Node.js is only needed for JavaScript tests; there is no frontend build or dependency installation.

In your **computer's terminal**, clone this repository and start the app:

```sh
git clone https://github.com/blakc-coffee/gitcraft.git
cd gitcraft
python -S -m gitcraft.server
```

Open **[http://127.0.0.1:8765/](http://127.0.0.1:8765/)** in your browser, then choose **Open playground**. If that port is occupied, use `python -S -m gitcraft.server --port 8766` and open the address printed by the server. On Windows, `py -3` can replace `python` if that is how Python is installed.

The landing page includes a short walkthrough, collaboration basics, and local setup guidance. Its example terminal is a static illustration; it never runs Git commands.

- **Home:** `/#/home` (also the default at `/`).
- **Workspace:** `/#/workspace`.
- **Commands:** `/#/commands`, with direct links such as `/#/commands/add`.

Choose the **GitCraft** brand to return Home. Moving between Home, Workspace, and Commands keeps your current browser drafts, terminal transcript, and selected workspace. Visiting Home alone makes no Git API requests; workspace initialization starts when you enter Workspace or Commands.

GitCraft creates **Little Leaf Books**, a fictional bookshop project, for you. You do not need to create or connect a repository inside the app. Stop the server with Ctrl+C in your computer's terminal.

**Practice is temporary.** Stopping the server removes its practice repositories. Browser editor drafts may remain locally, but they are not a backup of your commits or practice session. Your personal projects and this source checkout are separate from the disposable practice repositories.

## Take a job from the job board

Open **Job board** in the top navigation. Each job is an ordinary ticket from the Little Leaf Books crew (Dohn Joe, Priya and a CI bot). While you work, a teammate acts at the worst moment: they push first, edit the same line, or add something your change breaks. They act when you do something (commit, push, merge), never on a timer. The bench shows the ticket, crew chat, a state map and up to three hints. A job is delivered when Shared main has everyone's work, has no conflict markers and passes the CI page check, however you got there. Then **Job report** shows the timeline and what would have prevented the problem. There are 14 jobs: rejected pushes, same-line and delete/edit conflicts, a three-person conflict, a clean merge that breaks the page, a wrong file in a commit, a commit on the wrong branch, work lost to `reset --hard`, reverting a shared commit, a stale branch, a linear-history rebase, a teammate's force-push, and a secret key committed by mistake. Some jobs start with history already in place (for example a local commit you have not pushed yet); others wait for your first save or commit before a teammate acts.

## Find your way around

![Workspace with bookshop notes and native Git output.](gitcraft/web/assets/workspace.jpg)

*Edit a file, save it, then inspect, stage and commit your chosen content in the terminal.*

| Control | What it does |
| --- | --- |
| **Home / GitCraft brand** | Explains the playground and how to start, without resetting an active session. |
| **Workspace** | Opens the editor and Git terminal. Type a command, then press Enter or **Run command**. |
| **Your workspace / Dohn Joe's workspace / Shared** | Switches between two independent copies and their shared repository. Switching does not fetch, merge, or make edits. You control both people. |
| **File tabs + Save file** | Opens `index.html`, `styles.css`, or `README.md`. Saving writes a draft to the working file; it does not stage or commit it. |
| **Compare versions** | Shows the working file, prepared/staged content, or last committed content. These versions can differ. |
| **Commands** | Opens searchable explanations and examples. Your editor draft and terminal transcript stay in place. |
| **Files** | Opens file states and optional staging/commit helpers. Close returns focus to Files. |
| **History** | Shows actual commits and branch references. Select a commit to inspect its files; **Text view** provides a list. |
| **Compare** | Compares a branch across Your workspace, Dohn Joe and Shared, including remembered remote refs and uncommitted work. Reading it runs no commands. |
| **Help** | Offers explanations and optional ideas to explore. |
| **New branch / Share work** | New branch sits beside the branch selector; Share work stays in the sidebar. Both compose commands for the terminal; you still submit them yourself. |
| **Undo action** | Restores the whole playground to before its last mutating action, including other workspaces and Shared. This is one-step recovery, not standard Git undo. |

Use **Expand terminal** for more room for Git output; **Show editor** brings the editor back. **Preview site**, beside Save file, opens the saved website and updates after saves. Choose **Close preview** to return to the editor alone. In Workspace, Ctrl/Cmd+S saves the current editable draft. Up/Down in the command field recalls that workspace's commands from this browser session.

**Try a first change** opens an optional goal with explanations and inspection ideas. It does not edit files or run commands. **Compare versions** names the **Working file**, **Staged** content for the next commit, and **Last commit** separately from unsaved browser drafts.

## Make your first commit

This optional example adds opening hours to the sample website. Run these Git commands **inside GitCraft's terminal**, with **Your workspace** selected.

1. Run `git status` to see the current branch and file states.
2. Open **index.html**. Find `A small bookshop for curious readers.` and add ` Open Saturday, 10:00–18:00.` to that paragraph. Click **Save file**.
3. Run `git diff`. You should see the old and new lines. Saving changed the working file; nothing is staged yet.
4. Run `git add index.html` to stage its current saved content.
5. Run `git diff --staged` to review exactly what the next commit will contain. The workspace screenshot illustrates this distinction using a change to `README.md`.
6. Run `git commit -m "Add Saturday opening hours"` to create a local snapshot.
7. Run `git log --oneline` to find your commit, then `git status` to check what remains uncommitted.

The distinction to explore is **save → stage → commit**. Saving writes the file, `git add` selects its current content, and `git commit` records that staged content in local history. If you edit again after staging, those later edits remain unstaged until you add them again.

To see the page itself, choose **Preview site** beside Save file. You can change the reading list, try different styles, or write project notes instead of following this example.

## Look up a command without losing your place

![Reference for git add, showing purpose navigation, what changes, an example, and how to inspect staged content.](docs/screenshots/commands.png)

Open **Commands** in the top navigation. Browse **Inspect**, **Save work**, **Branch**, **Collaborate**, or **Start a project**, or search all 16 entries by command or intent, such as `stage`.

Each entry explains when to use the command, what changes, what stays unchanged, and how to check the result. **View examples** takes you to the examples. **Put in terminal** returns to Workspace and fills the prompt; it never executes the command. Read it, adjust file or branch names if needed, then submit it yourself.

`init`, `clone`, and `pull` are **reference-only** here. The practice repositories already exist. Receiving work is split into fetch and merge so you can inspect each effect.

## Compare workspaces

Open **Compare** in the left sidebar after a commit, push, or fetch. Choose a branch to see where its saved commit has reached, what each person remembers about Shared, and any uncommitted work in their current checkout.

![Comparison after a push: Your workspace and Shared have the new commit, while Dohn Joe's branch and remembered Shared ref still point to the earlier commit.](docs/screenshots/compare-workspaces.png)

This helps explain why pushing does not update Dohn Joe's files, or why fetching does not merge a branch. Browser drafts are labelled separately from saved files. **What is this useful for?** inside the drawer explains the distinctions. On small screens, scroll the comparison table sideways.

Opening Compare does not fetch, merge, stage or save anything; it uses the latest state inspected by GitCraft. Different commit IDs are not treated as proof that a branch is ahead or behind. Close the drawer or press Escape to return to the workspace.

## Try collaboration

One learner controls **two independent clones**. A push does not instantly update everyone's files.

| Place | What lives there |
| --- | --- |
| **Your workspace** | Your working files, staging area, local branches, and commits. |
| **Dohn Joe's workspace** | Another copy with its own files, staging area, branches, and commits. You make Dohn Joe's contributions yourself. |
| **Shared** | A local bare repository holding published history. It has no working folder to edit; inspect it through History. |

After the first-commit example, move your opening-hours change to Dohn Joe:

1. In **Your workspace**, run `git push origin main`. This publishes committed work to Shared; it does not send unsaved edits or change Dohn Joe's files.
2. Switch to **Dohn Joe's workspace** and inspect `index.html`. Switching alone has not received your update.
3. Run `git fetch origin`. Dohn Joe now knows about published commits, but their working files have not been merged.
4. Run `git merge origin/main`, then `git status`. Dohn Joe's branch now includes your change. Open `index.html` to inspect it.

![Dohn Joe's workspace after explicitly fetching and merging the opening-hours commit from Shared.](docs/screenshots/collaboration.png)

To explore the other direction, stay in Dohn Joe's workspace, add a short visit note to `README.md`, and save it. Run `git add README.md`, `git commit -m "Document the opening hours"`, and `git push origin main`. Return to Your workspace and run `git fetch origin`, then open **History** before merging.

![History after receiving Dohn Joe's published commit: origin/main is ahead of the current local main branch.](docs/screenshots/history.png)

*This is a real fetched state: Shared's known branch has moved, while your local main has not yet integrated the commit.*

Run `git merge origin/main` when you want to bring that work into your branch. If you deliberately make competing edits in both copies, Git may report a conflict. Inspect the affected file, decide how to combine the changes, then stage and commit the resolved version.

## Explore a branch

In either person's workspace, run `git switch -c reading-list`. Make and commit a different reading-list change, then run `git switch main` to compare files on main. Use `git branch` to see the branch names.

To bring your branch's committed changes into main, stay on main and run `git merge reading-list`. Creating a branch does not publish it; sharing is a separate action. Save drafts before commands that change repository state so Git uses the file content you can see.

## Find help and recover from mistakes

The explanation above the command prompt now uses the command result and the inspected Git state. For example, a commit with saved but unstaged edits explains that no commit was created and suggests reviewing `git diff` before choosing files to stage. A rejected push suggests receiving and inspecting history before combining work. Git's original output stays in the transcript, and hints never execute commands or resolve conflicts for you.

<details>
<summary>See an example of command feedback</summary>

![Native Git output for an unstaged commit attempt, followed by a plain-language explanation and a suggested inspection step above the prompt.](docs/screenshots/command-feedback.png)

</details>

If a connection or server error leaves the outcome uncertain, GitCraft says the command may have run and asks you to inspect before retrying. It does not retry automatically.

Requests have a 20-second waiting limit, including response reading. After an unconfirmed connection, use **Reconnect** to read the actual state before making further changes. Reconnecting never repeats a command. Browser storage failures show a warning: copy unsaved text before refreshing. Even available browser draft storage cannot restore commits or staging after the local server stops.

- **Not sure what happened?** Start with `git status`. Use `git diff` for unstaged changes and `git diff --staged` for staged changes. An empty diff does not necessarily mean all versions match.
- **Staged the wrong file?** `git restore --staged index.html` removes it from staging while keeping its working-file edits.
- **Want to discard unstaged edits?** `git restore index.html` replaces the working file with its staged version. Review the diff first: this discards those unstaged edits.
- **Need to recover a playground action?** Use **Undo action**. It restores the whole fixture, not just the visible person's copy. Unsaved browser drafts are kept separately.
- **Want a fresh start?** Open **Help → Reset this playground** and review the confirmation. Reset returns all three repositories to the starting state; it can be undone as the latest mutating action.
- **Command rejected?** Read the message and look up its supported form in Commands. This is a bounded Git terminal, not a general shell for `cd`, `ls`, or package installers.

## Host it for several learners

Locally nothing changes: `python -S -m gitcraft.server` listens only on loopback and the first visitor gets the ready playground. Each browser gets its own labs through a random session cookie (`HttpOnly; SameSite=Strict`, plus `Secure` when a configured origin uses HTTPS). Other visitors never see your repositories.

Hosted mode is opt-in. Give the public address the server should accept:

```sh
python -S -m gitcraft.server --bind 0.0.0.0 --origin https://gitcraft.example.com --trust-proxy
```

| Option (env var) | Effect | Default |
| --- | --- | --- |
| `--origin` (`GITCRAFT_ORIGINS`, comma-separated) | Extra Host/Origin accepted besides loopback | none |
| `--bind` (`GITCRAFT_BIND`) | Listen address | `127.0.0.1` |
| `--trust-proxy` (`GITCRAFT_TRUST_PROXY=1`) | Rate-limit by the last `X-Forwarded-For` address | off |
| `--idle-minutes` | Remove a session's labs after this idle time | never locally, 30 with `--origin` |
| `--max-sessions` (`GITCRAFT_MAX_SESSIONS`) | Concurrent sessions | 50 |
| `--labs-dir` (`GITCRAFT_LABS_DIR`) | Parent folder for lab repositories | system temp |

Fixed limits in `server.Limits`: 400 commit/merge commands per lab, 240 requests per minute per client address, 512 MB for all labs (new sessions are refused above it) and 32 MB per lab (an action that grows a lab past it is undone).

`Dockerfile` builds a `python:3.12-slim` + Git image that runs as a non-root user with labs on `tmpfs`; its header shows the `docker run` flags. `Caddyfile` is an example TLS reverse proxy. The server needs no outbound network.

### Free hosting on Render

`render.yaml` is a Render Blueprint for one free Docker web service. Render builds the `Dockerfile` and provides HTTPS, so the `Caddyfile` is not used there. Render also sets two environment variables that the server reads by itself: `PORT` for the listen port and `RENDER_EXTERNAL_URL` as the allowed origin, so no configuration is needed.

1. Push this repository to GitHub. The Blueprint deploys the default branch.
2. In the Render Dashboard choose **New > Blueprint**, pick the repository and apply it.
3. Open the `https://<name>.onrender.com` address Render shows.

What the free plan means for learners: the service sleeps after 15 idle minutes, and the first visit after that waits up to about a minute while it wakes. Sleeping or restarting wipes every practice lab. That is acceptable because labs are temporary anyway, but learners lose an unfinished job. Sessions live in one process, so keep it to one instance. `GITCRAFT_MAX_SESSIONS=20` is a cautious starting value, not a measured limit for 512 MB and 0.1 CPU. After the first deploy, check in Render's request logs that the rate limiter sees real client addresses (it uses the last `X-Forwarded-For` entry).

## Current limits

GitCraft is a **local-first prototype** with an opt-in hosted mode. Commands run native Git, but the environment is intentionally limited:

- Three supplied project files, up to 8 KB each; up to 12 branches per workspace and 60 visible known commits.
- Practice supports inspection, staging, commits (including `--amend`), branches (including `branch -m` and `branch <name> <rev>`), fetch, merge, pull (`--rebase` too), push (including `--force-with-lease` and `--force`), stash, reflog, `reset --soft/--mixed/--hard <rev>`, revert, cherry-pick and rebase onto a revision (`--continue`/`--abort`). Each is an exact allowed shape; interactive rebase, `--exec`/`-x`, `-c`, `config` and aliases are never accepted. A fuzz test (`tests/test_parser_fuzz.py`) checks that random and malformed input is rejected or maps to an allowed shape.
- No arbitrary repository imports, external remotes, GitHub login, live multiplayer between learners, AI grading, or production execution hosting. `origin` here points to local Shared, not GitHub.
- Installing Git, using an ordinary terminal, authenticating with a hosting service, and team review require practice outside this app. A suggested [real-Git transfer task](docs/TRANSFER-TASK.md) is included, plus a GitHub template in [`transfer/`](transfer/TICKET.md) where an Actions bot opens a conflicting pull request.

Beginner learning outcomes have not yet been validated in a learner study. Future plans are proposals, not shipped functionality.

## Development and checks

The server uses Python's standard library; the frontend is plain HTML, CSS, and JavaScript modules with no build step. Every screen takes its colours and type from the Workshop design tokens in `gitcraft/web/tokens.css` (see DESIGN.md). No frontend framework or animation dependency is required.

| Location | Purpose |
| --- | --- |
| `gitcraft/engine.py` | Disposable repositories, bounded native Git commands, state inspection, and recovery. |
| `gitcraft/incidents.py`, `gitcraft/scenarios/*.json`, `scripts/write_scenarios.py` (source of specs 03–14) | Incident drills: JSON ticket specs, bot teammates (Dohn Joe, Priya) acting with real Git in their own clones on learner events, the CI bot's read-only page check, outcome checks and the review timeline. |
| `gitcraft/server.py` | HTTP API, per-session labs, hosting limits and static app serving. |
| `Dockerfile`, `Caddyfile` | Container image and example TLS proxy for hosting. |
| `gitcraft/web/` | Landing page, job board, bench (workspace), job report and command reference. `app.js` routes between pages; `js/*.mjs` holds one module per feature (store, API, panels, editor, terminal, workspace, reference, board, job, report); `tokens.css` holds the design tokens and `workshop.css` the job screens. |
| `tests/` | Backend/native Git regression checks and JavaScript logic checks. |

Run Python checks with Git available on PATH:

```sh
python -S -m unittest discover -s tests -v
```

Run JavaScript checks with Node.js:

```sh
node --test tests/test_lessons.mjs tests/test_playground.mjs tests/test_feedback.mjs tests/test_connection.mjs
```

These screenshots were captured from the running app in a separate disposable session. The first-commit and two-way collaboration examples were executed against native Git. Browser checks used isolated headless Chromium without accessing a personal browser profile.

Automated coverage includes native staging and collaboration behavior, repository recovery, command feedback, bounded network requests, static asset delivery, and HTTP framing. Browser verification covers the landing page, navigation without repository mutation, draft/transcript continuity, keyboard focus, reduced motion, and desktop/mobile layouts. These checks verify behavior; they do not establish learning effectiveness or constitute a full accessibility audit.

For more detail, see [validation notes](design-qa.md), [performance implementation and measurements](docs/PERFORMANCE.md), [product context](PRODUCT.md), [design decisions](DESIGN.md), and [research, curriculum, and proposed PRD](docs/product-intelligence/README.md). Research includes historical alternatives; this README describes the current app.
