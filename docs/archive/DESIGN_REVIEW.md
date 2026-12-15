# Beginner-flow revision

User finding: the original workbench displayed too much information and assumed command knowledge. The revision removes the initial workbench, teaches file editing before staging/committing, and splits collaboration into receiving, combining and sharing. Commands are explained before execution; buttons and optional typing use the same native Git gateway. Help never costs an attempt or progress.

The frontend, design-taste and product-design-quality skills were already installed. No download, framework migration or third-party dependency was needed. Taste guidance was applied proportionally to hierarchy, density, typography, copy, accessibility and states; landing-page patterns do not govern this multistep product flow.

Reference principles: [GOV.UK question pages](https://design-system.service.gov.uk/patterns/question-pages/) for focused tasks; [WAI multi-page forms](https://www.w3.org/WAI/tutorials/forms/multi-page/) for logical steps and progress; [WAI notifications](https://www.w3.org/WAI/tutorials/forms/notifications/) for concise feedback and recovery. These support interface choices, not a claim of validated teaching efficacy. No GOV.UK package or visual identity is imitated.

Automated coverage includes separate edit/stage/commit milestones, fetch versus integration/share, safe progress restoration, explanatory step metadata, and preserving native repositories across lesson switching. The existing Git correctness and HTTP boundary checks remain in force.

Verification completed: 17 Python engine/HTTP tests and five JavaScript lesson tests passed, plus JavaScript syntax checks. Both guided lessons were completed through browser controls using real Git. An invalid time retained its step and exposed the filled-example helper; a mistyped command retained the typed text and step. Returning to a prior lesson and refreshing retained progress. Focus recovery was added for rejected typed commands. Heading focus and keyboard access were checked through the flow. Screen-reader testing and observation with actual first-time learners have not been performed.

Normal-view and narrow-view screenshots are `.impeccable/review/beginner-preview.png` and `beginner-mobile.png`. The first mobile capture exposed a low primary button; tighter spacing and a shorter opening put its bottom at about 559 CSS pixels in a 670-pixel-high test viewport, with no horizontal document overflow. Native screenshots were used after full-page captures with viewport overrides proved clipped. The viewport override was reset and the normal local preview left at a fresh introductory lesson. Light/dark colors are implemented through system preference; the browser's dark preference was inspected visually. No Lighthouse or complete automated accessibility audit was run.

Product boundary: this is introductory guided practice. A complete zero-to-independent course still needs terminal orientation, branch/conflict/recovery lessons and independent transfer assessment. Completion is not labeled mastery. Representative novice observation remains necessary before claiming the flow works for every beginner.

## Current file-first revision — 3 November 2026

Supersedes the guided stepper and graph-first home. Files/editor are primary; optional saved-site preview shows actual HTML/CSS. No start-time presets or automatic teammate contribution. Each learner authors changes and explicitly saves, prepares and commits. You and Dohn Joe are separate clones; viewing either does not mutate it. Graph/history and console start closed.

Verification: previous full Python suite passed 23 checks and JS suite passed 12 checks. After adding the three-file sample and read-only preview routes, nine targeted Python checks passed (new authored-project/isolation test plus eight HTTP tests). Desktop and mobile browser verification is recorded during the current iteration; no claim of beginner learning efficacy.

Responsive browser inspection: 1440×900 and 390×844 layouts inspected. Desktop file editing with side-by-side styled preview worked; narrow layout retained the editor with Files disclosure and preview toggle. Verified a manually authored book change appeared in saved preview, explicit prepare and commit produced a real history entry, and Dohn Joe retained their original book list. Fixed the mobile branch label so its accessible name remains available. History is closed by default and can be opened/closed independently.

Keyboard verification: Ctrl+S saved an authored README change without staging or committing it. Reset restored the original sample after disposable browser checks. Temporary viewport overrides were cleared. Native Git tests and JavaScript syntax checks passed; hosted execution, real beginner sessions and final theme selection remain unvalidated.

## Terminal-led revision
The user's correction is that Git execution and learning must remain the core activity. The terminal now stays open under a smaller editor, with a terminal focus view. README opens first so code boilerplate does not dominate. The intent guide explains commands; helper actions only suggest editable commands and never submit them. Enter/Run submits the native-Git request. The response transcript is per workspace, command recall uses up/down arrows, errors preserve the submitted text, and state summaries distinguish staged/unstaged changes. The browser prototype uses the existing real local Git repositories and a bounded gateway, not an unrestricted shell.

Verification: 12 JavaScript checks and syntax check passed. Browser executed git status, confirmed the actual ahead-of-origin state and retained its transcript. Suggesting git add README.md left output unchanged and only populated the prompt. An unsupported command produced an explicit no-command-ran response and remained editable. Existing learner commits and files were preserved; no fixture reset or automatic contribution was performed in this revision.
Mobile and desktop terminal checks: 390×844 and 1440×900 inspected. Enter executed native status/log/diff; previous responses remained in the transcript. ArrowUp recalled the last command. A command suggestion left the transcript unchanged. Responsive layout preserves Run command and a terminal-focus control; file saving remains available. The browser's temporary viewport override is cleared before handoff.

## Selected Split Workbench and latency revision
Implemented the user-selected side-by-side format with a tools sidebar and thin square scrollbars. Desktop and mobile were visually inspected; sidebar panels, command suggestion, native status output, preview, keyboard Run focus and no horizontal page overflow were checked. In-app capture failed, so a separate Brave QA tab provided rendered evidence. Full details and artifact paths are in design-qa.md. All 26 Python checks and 12 JS checks passed. Native view caching observes repository/worktree signatures, batches staged/committed blob reads and returns independent before/after state objects. Existing project files/commits were copied and verified for the optimized preview; original session remains intact.

## Commands reference
Commands now opens a dedicated page from the top navigation. The page explains 16 commands, supports purpose-based search, links official documentation and offers explicit prompt-only examples for commands supported by the playground. Route changes stay client-side and keep drafts and transcript. Browser verification passed in an isolated headless instance without touching Brave; see design-qa.md for checks and screenshots.

## Design-skill research and council — 3 November 2026

Decision: retain the revised global navigation, purpose groups, contextual command list, desktop explanation/practice split and selected theme. Revise concrete interaction defects. Use frontend-standards as coordinator, Impeccable for product refinement, product-design-quality for context and rendered verification, and Vercel Web Interface Guidelines for checks. Do not activate or globally install another skill for this task.

Criteria were set before proposals: beginner task clarity; accessibility/navigation; native Git truth and preservation; compatibility with the vanilla buildless stack; incremental capability versus overlap; update safety/maintenance; effort. Three fresh independent planner contexts reviewed the same brief read-only, followed by one round of anonymized peer review. All used the inherited model; no model diversity or guaranteed blindness is claimed.

| Candidate | Current source versus installed | Decision for GitCraft |
| --- | --- | --- |
| [Impeccable](https://github.com/pbakaus/impeccable/blob/9fadc41729c38fd47d7ae622b501558653f9d2e9/.agents/skills/impeccable/SKILL.md) | Upstream 4.8.0; installed 4.5.0. Current language strengthens Operate/Read restraint; installed already provides those modes and brief precedence. | Best existing primary design workflow. No specific missing capability established by updating. |
| [Taste](https://github.com/Leonxlnx/taste-skill/blob/12af471f627f866411b4bd785b19646d3672784c/skills/taste-skill/SKILL.md) | Installed payload excludes product UI. Upstream now has a separate [app-screen workflow](https://github.com/Leonxlnx/taste-skill/blob/12af471f627f866411b4bd785b19646d3672784c/skills/taste-skill/references/app-screens.md), style selection and browser inspector. | Meaningful scope expansion, but overlaps existing guidance. Its author-reported desktop studies do not establish beginner/mobile Git usability. No update activated. |
| [Anthropic frontend-design](https://github.com/anthropics/skills/blob/ca45fc496a3436251f191354091d557da31c15b5/skills/frontend-design/SKILL.md) | Not installed separately; current source emphasizes intentional brief-specific visual choices and purposeful motion. | Useful alternative; no uncovered capability beyond the installed product workflow. |
| [Vercel Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines/blob/main/command.md) | Installed 1.0.0 wrapper deliberately fetches the latest checklist. Fresh rules read for this review. | Use the installed wrapper for semantics, focus, forms, motion and overflow. React-specific skills do not fit this vanilla app. |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Not installed. Searchable local UX/style/stack guidance and Python tooling. | A broader research catalog is not this build's demonstrated gap. Avoid additional overlapping guidance and tooling maintenance. |

This is a fit comparison, not a universal ranking or controlled benchmark of skill quality. Repository stars and catalog size were not decision criteria. Exact Impeccable and Taste revisions above were downloaded with the system skill-installer into ignored artifacts/skill-review staging folders. Installed/global skills and hooks were untouched; staged scripts were not executed. The review found broad reference/script changes, so these are not silently promoted as safe or beneficial upgrades.

Proposal A emphasized availability copy, mobile content order, tablet order and search announcements. B prioritized the hidden-route save bug, a real examples control and search semantics. C emphasized mobile practice access, tablet source/visual order and source freshness. Peer rankings were B/C/A, B/A/C and B/C/A; reviewers recognized their own proposals. The chairman selected B because it protects learner-authored files, incorporating C's tablet-order correction and A/C's mobile-access guidance. The only material difference was how much mobile content to reorder: a nearby focus-moving examples control was the smaller supported change.

Confirmed and corrected findings:

- app.js:251 — Ctrl/Cmd+S could request a save of the hidden workspace draft from Commands. Reproduction intercepted and aborted one save request, preserving native files. The shortcut is now gated by visible Workspace and initialized state.
- app.js:286 — action-looking inert availability span replaced with descriptive text and a real View examples/View syntax control, focusing the relevant heading without route change or execution.
- style.css — removed the intermediate-width CSS reordering that disagreed with DOM traversal. Mobile and tablet follow the source reading sequence.
- app.js:278 — search results announce counts politely and distinguish the retained command from matches. Typing does not navigate, select a command, replace detail DOM or restart its animation.
- style.css — default search placeholder measured 3.54:1. Theme-muted text replaces the browser default; representative placeholder and secondary-text ratios now pass 4.5:1.

Validation is bounded to rendered desktop/mobile inspection plus tablet/320px reflow and interaction checks, not a complete accessibility certification. No screen-reader session, actual 200% browser zoom test or learner efficacy study was performed. Search/group navigation should still be observed with beginners before broader redesign. A reproducible failure to discover commands or transfer to real Git would justify revisiting this decision.

## Control audit and placement cleanup — 8 November 2026

Decision: keep contextual command helpers while reducing permanent controls. Removing all helpers would weaken beginner discovery; keeping every duplicate would retain clutter. Kept the selected terminal-led layout and theme. The council was attempted but agents hit a usage limit before complete proposals/peer review, so this is a source/browser-verified implementation decision, not a completed council outcome.

Removed the one-option project selector and its frontend lesson-switch handler, duplicate footer terminal-focus control, redundant About this sample action and quickEdit function, manual preview Refresh/Back controls, and misleading clickable history-state summaries. Removed orphaned CSS for these controls. Legacy lesson APIs/fixtures remain intentional tested compatibility, not assumed dead code.

Control inventory and placement:
- Sidebar: Files, History, Compare, Help and Share work. Drawers close one another; close buttons and Escape restore focus.
- Files: select file; explain files/staging; staged and unstaged command suggestions; commit message composer. Shared hides unusable staging helpers.
- Editor: Save file and a single Preview site/Close preview toggle. Preview updates after saved content changes. File tabs and Working/Staged/Last commit views remain. Snapshot tabs retain the selected commit, including in Shared; empty Shared file controls are hidden.
- Branch bar: current branch selector and New branch composer together. Selecting/composing a branch fills the terminal; no command runs.
- Terminal: explicit Run command, optional first-change help, Expand terminal/Show editor and conditional Reconnect. Expansion has a pressed state. Helpers close covering panels before returning focus to the command field.
- Sharing: Suggest fetch, Suggest push and Put merge in terminal. A compact helper dialog replaces the full-width sheet; only its actual opener is marked expanded.
- History: native commit selection, text alternative and Close. State counts are information, not fake navigation to hidden controls.
- Compare: selected branch and Close, with native-state comparison unchanged.
- Help: optional goal, project-note handoff, three exploration entry points, topic disclosures, reference links and reset with confirmation/cancel.
- Commands: five purpose links, all 16 command entries, search/clear, example jump, reference-only availability, put-in-terminal and external documentation links.
- Status bar: Undo action, with an all-workspaces recovery tooltip. It remains visible on mobile.

Checks: all 24 static button IDs were exercised across the control audit and recovery suite; dynamic file/stage/unstage/branch/share/merge/commit/reset controls and all 16 reference pages were checked. Native save/stage/commit, Undo and reset ran only in disposable fixtures; helper/navigation assertions compare repository views and command counts to ensure no execution. First-use/recovery checks additionally cover lost mutation replies, storage failure, failed startup, timeout, and Shared recovery. 29 JavaScript checks passed. No backend execution logic changed in this cleanup.

Desktop/tablet/mobile and 390x550 short viewport checks passed with visible prompt and Undo, no page overflow and no browser errors. Reviewed screenshots of the workspace, file drawer and compact helper dialogs. Covered panes are inert while overlays obscure them; closing restores interactivity. Physical-device keyboard and full screen-reader/browser-matrix testing remain unperformed. No Brave session or existing learner repository was modified.
