# GitCraft presentation: Split Workbench

The user selected the Split Workbench image and requested a tools sidebar and thinner square scrollbars. The desktop app uses a narrow tools rail, file tabs and editor on the left, and a larger persistent native-Git terminal on the right. Help, History, Files and Share work are disclosed from the rail. Branch creation sits beside the branch selector, Preview site sits beside Save file, and Undo action sits in the status bar. Workspace and Commands are persistent top-level navigation beside the brand. Command helpers only suggest text; Enter/Run is required. On narrow screens the editor sits above the terminal and the rail stays accessible. Terminal focus can hide the editor.

Selected source: artifacts/split-workbench-reference.png. Charcoal/zinc/ivory with muted amber actions follows that selected image; no final global restriction on later themes. Keel, Quarry and Signal Console remain earlier named references whose actual artwork was not supplied. No invented fidelity to those themes is claimed.

All app overflow uses 5px square-corner scrollbars in Chromium with theme colours; Firefox uses its native thin scrollbar styling. Forced-colour mode retains platform accessibility. System sans typography and monospace file/terminal content preserve the buildless stack. Native Git state and existing learner-authored content remain authoritative.

The main learning loop remains inspect → edit/save → diff → stage → commit → share, without gates or automatic task completion. Explanation, native output and the repository's actual state provide feedback. A site preview is optional through Files. Desktop/mobile screenshots and interaction verification are recorded in docs/archive/design-qa.md.

## Command reference revision — 3 November 2026

Replace the oversized introduction and all-command sidebar with a compact heading, search across the full catalog, five purpose links and a short list for the selected purpose. Selected command, purpose and global page each have distinct current-location styling. These are ordinary navigation links with native keyboard behavior, not ARIA tabs. Desktop explanations and practice examples share the available width; mobile uses one page scroll and wrapping command links. Search results span all purposes; choosing a purpose clears search. Examples fill the terminal without executing. Each command includes a suggested inspection command and what to look for. These descriptions are reference material, not live results.

Use existing frontend-standards, product-design-quality and Impeccable guidance. The installed Taste payload targets marketing surfaces; current upstream also offers a separate app-screen workflow. No additional overlapping skill or animation dependency was needed. Native CSS transitions take 140–180ms and respect reduced motion. Retain the selected theme, 5px square scrollbars and native Git behavior.

Research: [Primer underline navigation](https://primer.style/product/components/underline-nav/) supports navigation between related views; [NN/g progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) supports keeping secondary detail available without displaying everything at once; [NN/g menu design](https://www.nngroup.com/articles/menu-design/) supports visible navigation and clear current location. The official [Impeccable](https://github.com/pbakaus/impeccable) and [Taste Skill](https://github.com/Leonxlnx/taste-skill) sources were reviewed before choosing the installed guidance. These principles inform the design; learner preference and learning effectiveness still need direct testing.

Council follow-up: retain this structure and selected theme. Availability is plain text; View examples is a genuine control that moves focus to the examples without changing route or executing. Keep tablet visual order consistent with source order. Search announces counts and identifies the retained detail without automatically selecting a result; typing does not rebuild or animate that detail. Save shortcuts operate only while Workspace is visible. Placeholder text uses the theme's muted foreground for readable contrast. See docs/archive/DESIGN_REVIEW.md for the source comparison and council decision.

## Optional workspace comparison

Compare in the existing sidebar opens a read-only drawer. It compares the same selected branch's native ref across You, Dohn Joe and Shared, separately from each person's remembered origin ref. Commit messages and IDs come from the existing inspected state; missing/truncated details are labelled instead of inferred. Different IDs do not establish ancestry. Uncommitted work is explicitly associated with each person's current checkout; browser drafts are separate.

Keep the main workspace free of permanent comparison panels. The drawer uses the selected square charcoal/amber theme and thin scrollbars, a semantic table with a focusable horizontal scroll region on small screens, a short explanation and optional usage disclosure. Opening it sends no requests and executes no commands. Close/Escape returns focus to Compare; underlying editor/terminal controls are inert while covered, and route/panel changes restore them. Existing reduced-motion guidance applies. The comparison increment added only this drawer; persistence and additional experiments remain deferred.

## State-aware terminal feedback

Keep the native transcript and existing feedback area above the prompt. A short summary states the observed result, followed by one practical hint. No additional panels, automatic fixes, command retries or service dependencies. Common learning mistakes use neutral guidance; unknown system failures use the existing error color. Browser drafts are distinguished from saved working files, and uncertain HTTP/network outcomes are not described as successful, rolled back or definitely unexecuted.

Render text nodes rather than injecting output as HTML. Feedback is announced atomically in the terminal's existing status region; the duplicate footer announcement is cleared for these messages. Suggested commands, workspace switching, Undo and reset clear stale command verdicts. On mobile the feedback area has room for both summary and hint while retaining the prompt and a scrollable transcript.

## First-use and connection continuity — 8 November 2026

Keep first-use guidance inside Help, reached through Try a first change in the terminal heading. The goal invites a learner-authored README contribution; optional consequence and inspection explanations do not gate exploration. Shared has no editable files, so its notes action explicitly returns to Your workspace. Use canonical Working file, Staged and Last commit labels; never use Saved as a synonym for both a disk write and a commit. Browser drafts have their own label and an explicit warning when recovery storage fails.

Reconnect inspects actual state after an uncertain connection, never repeats a mutation, and restores visible focus. Requests have a bounded waiting period. This is interruption recovery within the local runtime, not durable session hosting. Preserve the charcoal/amber theme, thin square scrollbars, terminal priority and optional editor. Current verification and limits are in design-qa.md.

## Landing page — 8 November 2026

The default root and #/home introduce GitCraft with an asymmetric charcoal/amber hero, self-hosted Manrope, genuine product previews, a short native-Git usage sequence, a single-learner collaboration explanation and local setup/FAQ. Workspace and Commands retain their original hash paths and typography. The brand returns Home. Preview buttons change captured images only; native CSS/Web Animations add short entry, scroll-entry and image-selection feedback, with content visible by default and static reduced motion. Existing theme alternatives remain future options.

The saved Herding warm-charcoal reference informed surfaces and spacing; the established square amber app controls take precedence over its gradient/rounded components. Product screenshots are genuine disposable-session captures. Detailed source provenance, routing decision, council and verification are in docs/LANDING-DESIGN.md.

## Landing page direction locked: Blueprint (30 November 2026)

The user selected and locked the **Blueprint** concept for the landing page: `artifacts/landing-concepts/blueprint.html`, with reference captures `blueprint-hero.png` and `blueprint-full.png` (1440px, laptop only). Light graph-paper ground (`#f4f2ea`), navy ink (`#17306e`), blue line (`#2f6fdb`), orange-red marker (`#e2552d`) for HEAD and focus; monospace labels with system sans headings; square 1.5px-bordered buttons; a commit graph drawn as an annotated technical drawing with a title block; steps as "Sheet 01–03". This replaces the charcoal/amber Manrope landing (the Workspace and Commands app screens are not covered by this decision). Riso Zine and Night Garden were the rejected alternatives. Not yet implemented in `gitcraft/web/`.

## Theme locked: Workshop (2 December 2026)

Supersedes the Blueprint landing lock above. The user chose **Workshop** for the whole product (landing page and app). Reference mockups at 1440px (laptop only) in `artifacts/app-themes/`: `workshop-landing`, `workshop-board` (job board), `workshop` (bench / workspace), `workshop-review` (job report), with tokens in `workshop-tokens.css`.

- **Palette:** kraft `#d9c4a3` / `#cdb48d` with a faint dot texture, paper `#fbf7ef` / `#f1e7d4`, ink `#2b2118`, muted `#6f5d48` (`#54452f` on kraft), stamp red-orange `#b3390b` (you, on hold; darkened from the mockup's `#c2410c` so it passes 4.5:1 on paper), green `#3f6212` (done), Dohn Joe `#1d4ed8`, Priya `#7e22ce`, steel `#334155` (terminal).
- **Type:** slab serif for headings (Rockwell / Roboto Slab / Georgia), system sans for body, monospace for code and labels.
- **Pieces:** 2px ink borders with offset shadows; job tags with a peg hole; rubber stamps for status (ON HOLD / OPEN / DONE / DELIVERED); sticky notes for teammate messages; steel terminal; small tilts only on tags and notes, never on the editor or terminal.
- **Vocabulary:** Job board, Bench, Manual (field guide), Job reports. Teammates are "the crew".
- **Guardrail:** the decoration stays on cards around the work. The editor and terminal stay flat, untilted and high-contrast so the app doesn't become messy as screens grow.

Rejected alternatives: Blueprint, Transit, Control tower, Soft clay, Notebook, Night IDE, Team thread, Riso Zine, Night Garden.

### Implemented in M0 (2 December 2026)

- `gitcraft/web/tokens.css` holds the Workshop tokens. The workspace and command screens keep their layout but now read their colours from these tokens; the terminal is a dark steel scope inside the light workspace. All text/background pairs used were checked at 4.5:1 or better.
- The landing page (`#/home`) is rebuilt in Workshop style in `index.html` + `landing.css`. It describes only what ships today (bookshop project, real Git, your copy and Dohn Joe's copy, Shared, help, undo); job tickets and teammates who act on their own are milestone M2 and are not claimed. It has no JavaScript of its own; the old preview switcher, scroll animations, screenshots routes and Manrope font were removed.
- Slab headings use Rockwell where installed and fall back to Georgia; no font file is shipped.
- The full Workshop layout for the bench (workspace), job board and job report is milestone M3.

### Implemented in M3 (2 December 2026)

- **Job board** (`#/jobs`, `js/board.mjs`): peg-hole job tags in a three-column grid with small alternating tilts, "good first job" sticky labels, area chips and status stamps (OPEN / IN PROGRESS / DONE), filters (All, Good first, Conflicts, Undo, Sharing), and a crew card plus a note explaining that teammates act on learner events and outcomes are checked on Shared. Tags are buttons; opening one starts or resumes that job and goes to the bench.
- **Bench** (`#/workspace` while a job is open, `js/job.mjs`): a 300px kraft column between the tool rail and the editor holds the ticket tag (checks as boxes, stamp OPEN / ON HOLD / DELIVERED), a live **state map** (your working files, staging, commits, Shared main, Dohn Joe's and Priya's copies; rows that changed with the last action are highlighted), crew chat as sticky notes (the CI bot on grey), the 3-level hint ladder (focus moves to each revealed hint), and Job board / Free practice / Restart links. The editor and terminal are unchanged: flat, untilted, high-contrast.
- **Job report** (`#/report`, `js/report.mjs`): DELIVERED stamp, a two-lane timeline (you vs the crew and CI) from the server's event log, outcome checks, "What happened", a "What would have prevented it" note, and your copy's history before the crew acted and at delivery. Before delivery it shows the current checks and says the report is written once Shared passes them.
- Styles live in `workshop.css` (tokens only, no inline `style=`). Screens checked at 1440×900; captures in `artifacts/m3/` (not committed).
