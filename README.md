# GitCraft

**Learn Git by doing the work.**

Edit a small bookshop website, run real Git commands, and fix the problems a team runs into: rejected pushes, merge conflicts, lost work. Nothing to install.

**Live:** [gitcraft-6i5w.onrender.com](https://gitcraft-6i5w.onrender.com). It is on a free plan, so the first visit after 15 quiet minutes waits while the server wakes up.

![GitCraft landing page: the headline “Learn Git by doing the work.” beside an example task card and a Git terminal.](docs/screenshots/landing.png)

## How it works

1. Open **Open playground**, or pick a job from the **Job board**.
2. On your first visit, a short tour dims the page and explains each part of the screen. Replay it any time from **Help > Take the tour**.
3. Follow the yellow **step guide** above the workspace. In free play it walks the Git loop (edit and save, `git add`, `git commit`, `git push`); inside a job it follows that job's own path to completion. **Put in terminal** fills in the command for you, and **All steps** shows the whole path.
4. Drag the dividers between the job, the editor and the terminal to resize them (arrow keys work too; double-click resets).

![The step guide: Step 1 of 5, with the command and a Put in terminal button.](docs/screenshots/step-guide.jpg)

## Jobs

There are 17 jobs from the Little Leaf Books crew: **Dohn Joe**, **Priya** and a **CI bot**. While you work, a teammate pushes first, edits the same line or breaks the page. Each job shows a checklist, crew chat and hints, which appear one at a time when you ask. A job is done when Shared has everyone's work and the page check passes.

Jobs are grouped into three levels (Starter, Core, Advanced), and the board suggests the first unfinished one. When you finish a job, the step guide links straight to that next one. Any job can still be taken in any order. Each job report ends with steps to repeat the job on your own GitHub repository.

Finished jobs are saved in your browser, so they stay marked **DONE** after the server restarts. There are no accounts and nothing is sent anywhere. To continue in another browser, copy a progress code from the job board and paste it there.

## When you get stuck

- **A command is refused:** GitCraft answers "Did you mean …?" with the closest supported command and why, and a button puts it in the terminal. Common forms such as `git add .`, `git commit -am` and `git checkout main` work as usual.
- **Git reports an error:** the terminal explains it in plain words and names the next command (stash before a pull, finish or abort a conflict, pick a new tag version).
- **A merge, rebase, cherry-pick or revert is paused:** a bar above the workspace says so, for example "Rebase in progress, step 1 of 2", with Continue and Abort.
- **Out of hints:** "Still stuck?" offers the full answer, Undo, Restart, or a link to report a problem with the job.
- **Your last command broke a check that was passing:** the ticket says which one, with Undo.
- **The server restarted:** Reconnect offers to reopen the job you were in.

## Run it locally

You need Python 3.10+ and Git.

```sh
git clone https://github.com/blakc-coffee/gitcraft.git
cd gitcraft
python -S -m gitcraft.server
```

Then open [http://127.0.0.1:8765](http://127.0.0.1:8765).

## Hosting

The live site runs on Render's free plan from `render.yaml`, which builds the `Dockerfile`. Every push to `main` redeploys. Practice repositories are temporary and are wiped when the server sleeps or restarts.

The free plan sleeps after 15 idle minutes, so `.github/workflows/keep-awake.yml` requests the home page every 10 minutes; a failed run emails the repository owner. The server writes anonymous `event=` lines to its log (session started, job opened or resolved, browser errors), which Render's Logs tab shows. See the [privacy page](gitcraft/web/privacy.html).

## Development

The app uses Python's standard library and plain HTML, CSS and JavaScript, with no build step.

```sh
python -S -m unittest discover -s tests
node --test "tests/*.mjs"
```

GitHub Actions runs both suites on every push (`.github/workflows/tests.yml`).

More detail is in [docs/BUILD-LOG.md](docs/BUILD-LOG.md), [DESIGN.md](DESIGN.md) and [docs/INCIDENT-DRILLS.md](docs/INCIDENT-DRILLS.md).

## License

MIT. See [LICENSE](LICENSE).
