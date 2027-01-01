# Moondex

Moondex provides nine self-contained shared skills for Claude, Codex, and agy,
with Codex plugin support: coding guidance, code quality setup, opt-in TDD/Tidy First,
prompt deepening, requirements interviews, three thinking/review skills, and
approval-gated multi-agent orchestration.
It has no execution runtime or hooks.

## Repository rules

- Keep `.codex-plugin/plugin.json` as the metadata source of truth and the
  `moondex` name aligned across metadata and documentation.
- Expose only `skills/`, with exactly `project-guidelines`, `code-quality-setup`,
  `tdd-tidy-first`, `deepen`, `grill`, `competitor-review`, `contradiction-audit`,
  `decision-questions`, and `moon-orchestration`.
- Keep general coding principles in `project-guidelines`; language setup belongs
  in `code-quality-setup/references/`. Keep opt-in TDD workflow and code/test idioms
  in `tdd-tidy-first` and its own references. Load only relevant language references.
- Keep `tdd-tidy-first` and `deepen` explicitly selected through their respective
  `agents/openai.yaml` files (`allow_implicit_invocation: false`). Distinguish TDD
  instruction installation from one-test `go` execution; preserve other skills' defaults.
- Preserve the source attribution and four depth questions in `deepen`. Present
  the rewritten prompt as a non-executing proposal for the user to accept, revise,
  or reject. Do not save files or execute the proposed task merely on invocation.
  Suggest `grill` for narrowing and confirmation without requiring it as a dependency.
- Keep `grill` interactive: group currently answerable frontier questions with
  recommended answers, investigate facts directly, and ask the user for decisions.
  Finish with a separate 5–8-line summary including exclusions. Require an immediate,
  unconditional `yes` or `네` before follow-up work; round answers are not final approval.
- Keep `competitor-review` focused on three weak assumptions, failure mechanisms,
  early warnings, and stop criteria; `contradiction-audit` on quoted conflicting
  claims and choices; `decision-questions` on questions without supplying answers.
  Preserve the alexconia prompt idea attribution and use generic public examples.
- Use `moon-orchestration` on explicit `/moon-orchestration` or plugin invocation,
  or multi-agent orchestration work. Route new features through design, HTML approval,
  implementation, and review; refactors through exploration and implementation/review
  (add design gates for major architecture changes); small fixes directly to scoped checks.
- Route worker execution by host environment: Hide (`hide mission`), Orca
  (three-layer delegation), or pure local CLI fallback, without making any
  runtime, hooks, or global setup a required dependency.
- In Hide, for code implementation, refactoring, and multi-task work, let the
  work thread or session act directly as the `hide mission` Conductor without an
  intermediate orchestrator. Keep `scope: pr`, prohibit direct implementation
  file edits by the Conductor, and preserve model tiers and design/public/final
  approval gates. Spawn `codex` implementation workers and `claude` cross-review
  checkers with `hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>`
  (binding `--agent-id` and `--reviewer`), coordinate fixes via `hide letter send`
  and `hide mission record`, and do not fall back to direct `codex exec` or
  `claude` terminal calls. Keep interactive design and interviews direct, use
  `hide mission` selectively only for heavy research or parallel exploration,
  and write handoff plans in mission-node format (node steps, `depends_on`,
  recommended CLI/tier, and `criteria`).
- In Orca, keep three role layers: the intake/briefing/relay bot only receives
  requests, starts a repository worktree orchestrator, and receives/reports final
  results; it does not manage implementation/review workers directly. The worktree
  orchestrator coordinates routing, design, tiers, validation, and cross-review;
  it delegates actual file edits and cross-review to execution/review workers
  and does not edit implementation files directly. Workers perform scoped
  implementation/tests/validation or review and report to the orchestrator.
- In Orca, delegate through supervised workers using
  `orca orchestration worker-start --agent <codex|claude> --model <id> --effort <level>`:
  use `--agent codex` for implementation and `--agent claude` for cross-review,
  with `--environment local --worktree current` and `--spec` or `--spec-file`.
  Pass host-local tier mappings as `--model` and `--effort` together. Direct
  terminal invocation of `codex exec`, `claude`, or other implementation/review
  CLIs is prohibited in Orca. Coordinate questions, escalations, and `worker_done`
  through Orca orchestration mail; aggregate results only after all workers are
  settled (completed, failed to start, stopped, or abandoned). Delegate important
  review fixes and revalidation to implementation workers through the same route.
  Only in a non-Hide, non-Orca pure local CLI environment may direct
  implementation/review CLI invocation serve as a fallback, with
  host-local model/reasoning flags. Do not select that fallback in Hide or Orca;
  report blocked execution as incomplete. This conditional routing does not
  require any runtime, hooks, or global setup.
- Keep orchestration design as deepen (only on explicit user selection or consent,
  otherwise inline 4-axis deepening), grill (preserving its approval rules), an
  ASD-STE100 English draft translated to Korean, and interactive HTML via optional
  external into/visualize skills with inline fallbacks. Require explicit HTML design
  approval before code edits, implementation workers, or PRs; revisions and conditional
  agreement require renewed approval.
- Assign each orchestration task a model tier by difficulty and risk: Light for
  docs/configuration/boilerplate/simple tests, Standard (default) for ordinary features
  and PR cross-reviews, Deep for core architecture, security/ACL/concurrency,
  complex debugging, large refactors, and important PR reviews. Show recommended
  [실행 CLI · 티어] per Phase/Task in the design plan and interactive HTML; the owner
  must review, adjust, and approve tiers with the design at the HTML gate. Reflect
  changes in the document and obtain renewed approval. Do not hardcode model IDs or
  vendor model names in the skill; resolve tiers at execution through host-local
  mappings (such as global memory or CLI configuration) into model/reasoning flags
  for implementation and review CLIs, without requiring a particular global setup.
- Implement in an isolated worktree with available coding CLIs. Verify actual command
  results before an authorized push and Draft PR. Distinguish design approval, public
  push/PR approval (including small-fix Draft PRs), and final approval for PR merges
  or external releases/deployments/posts. Keep PRs Draft with no auto-merge.
  Cross-review feature/refactor diffs once with a different review CLI, address important
  findings, revalidate, and report for final approval. Do not require a specific harness,
  runtime, hooks, global setup, or other skills.
- Do not include personal information, personal examples, local user paths, or
  agent-specific harness dependencies in skills. Use each host's available tools
  without requiring a particular orchestration system or another installed skill.
- All skills must work when copied individually into a flat shared skills directory,
  as well as in the Codex plugin layout. Include the entire skill directory with
  its references and policy files; keep relative links within that skill.
- All skills must work without checkout scripts, runtime, hooks, or global configuration.
- Preserve target-project rules and existing configuration. Distinguish automated
  checks from review judgments without adding a recurring review pipeline.
- The repo-local marketplace source is intentionally `../`, resolved from the
  `.codex-plugin/marketplace.json` parent to this exact plugin root.
- Packaging checks prove discovery and file availability, not future model behavior
  or host enforcement of invocation policies.
- Keep manifest fields compatible with the Codex plugin specification. Do not add
  runtime inventories, workflow state, worker profiles, or hooks for these skills.

## User invocations

Shared installations use host-supported skill selection, including `/deepen`,
`/grill`, and natural-language triggers. Explicit selection remains required for
`deepen` and `tdd-tidy-first`. Codex plugin invocations are:

- `$moondex:project-guidelines` — write or merge local AGENTS.md coding principles.
- `$moondex:code-quality-setup` — configure local checks and uncovered review criteria.
- `$moondex:tdd-tidy-first` — merge opt-in TDD/Tidy First rules or execute one planned test on `go`.
- `$moondex:deepen` — analyze and rewrite a task for greater depth, then let the user decide.
- `$moondex:grill` — interview the user through frontier rounds and confirm requirements.
- `$moondex:competitor-review` — review three weak assumptions and define stop criteria.
- `$moondex:contradiction-audit` — quote conflicting claims and present resolution choices.
- `$moondex:decision-questions` — provide ten questions to consider before deciding, without answers.
- `$moondex:moon-orchestration` — coordinate task routing, approved HTML design, isolated implementation, Draft PRs, and one cross-review; await final approval.

## Validation

Run from this checkout before handing off plugin changes:

```bash
python3 -m json.tool .codex-plugin/plugin.json >/dev/null
python3 -m json.tool .codex-plugin/marketplace.json >/dev/null
python3 -m unittest discover -s tests -v
git diff --check
```
