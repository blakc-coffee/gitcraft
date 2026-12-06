# Job: Saturday hours (on real GitHub)

You have played this kind of job on the GitCraft bench. This time it happens on a real
GitHub repository, with a real pull request from Sam and a real CI check.

## Set up (once)

1. On GitHub, create a repository from this template (or push these files to a new
   empty repository of your own).
2. Settings > Actions > General > Workflow permissions: tick
   **Allow GitHub Actions to create and approve pull requests**, then Save.
3. Clone your repository to your computer.

## The job

1. Actions tab > **Start the drill (Sam opens a PR)** > Run workflow.
   Sam opens a pull request with Saturday hours and a story-time item.
2. The shop owner just told you the real hours: `Open Saturday 10:00 to 16:00.`
   On your own branch, add that line in README.md just above `## Files`,
   push the branch, open a pull request and merge it into main.
3. Sam's pull request now has a conflict, and Sam has the wrong hours.
   Land Sam's pull request so that main has:
   - exactly one hours line, the owner's: `Open Saturday 10:00 to 16:00.`
   - Sam's `<li>Saturday story time</li>` in index.html
   - no conflict markers, and a green **Page check**.

The **Page check** log on main says `Job delivered` when you are done.

## Rules of the house

- Do not force-push main. Fix the conflict on Sam's branch (or a new branch from it).
- Do not just close Sam's pull request: Sam's story time has to survive.
