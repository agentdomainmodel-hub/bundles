# External-Fact-Driven Coding

A host-neutral `adm` Model Bundle for recording first-hand facts about uncontrollable external systems, anchoring technical decisions and negative knowledge to those facts, and keeping mechanically verified unidirectional links to the code and tests that depend on them.

## 1. When to Use / When Not to Use

- **Use when**:
  - Your code builds on external websites, third-party APIs, external agent runtimes, browsers, or public protocols/policies that change without notice (crawlers, provider adapters, platform integrators).
  - External shifts repeatedly force you to guess which files, workarounds, or assumptions in your codebase are affected.
- **Do not use when**:
  - You control the full stack or build solely on stable standard protocols.
  - The integration is a trivial SDK call with no subtle behavioral constraints or workaround history to maintain.

## 2. Core Principles

1. **Separate first-hand facts from design decisions**: Record confirmed external behavior (`Observation`) without speculation or workarounds, and keep design choices, workarounds, and rationale in a separate Entity (`TechTopic`).
2. **Give each behavioral axis independent identity and concise verification evidence**: Group facts by behavioral axes that change and are re-verified together instead of dumping everything into prose on `ExternalSystem` or logging every single probe. Each `Observation` carries a concise 1–2 line `verified` handle (date + commit/URL/version) so future checks track only drift since last verification.
3. **Maintain unidirectional, mechanically verified code links and keep decisions out of comments**: `TechTopic.code_links` points from the model to code (`path/glob`, `path#symbol`, or `path#label` via neutral kebab-case `@label` comments) and guarding tests (`verified_by`). Code never embeds model IDs, and code comments explain only what the code does and local mechanics rather than duplicating external facts or design rationale. Model policy `SyncCodeLinks` ensures links are checked before edits (`for-file` / `--diff`) and verified after edits (`verify-links`).
4. **Question requirements against external boundaries**: Treat explicit external limits, delays, or non-support as design signals (`RequirementLine`)—redraw the requirement line before committing to fragile workarounds.
5. **Write proportionally to risk and leave implementation details in code**: Apply the deletion test (`RiskProportionalRecords`)—track only what would let a future session break code if deleted, prioritizing rejected alternatives and non-goals while leaving code-readable constants, branches, and file lists to `code_links`.

## 3. Adoption & Adaptation Guide

### Adoption Modes

- **Semantic graft (Mode B — most common)**: Graft `ExternalSystem`, `Observation`, `TechTopic`, `RequirementLine`, `SyncCodeLinks`, `.adm/scripts/code-links.py`, and optionally `service observe` into an existing coding model.
- **Whole bootstrap (Mode A)**: Start a dedicated integration/adapter model from this bundle, then remove `bundle.yaml`, `CHANGELOG.md`, and `examples/` after setup.
- **Standalone + `.admaware` (Mode C)**: Stand up `ExternalSystem` and `Observation` as a shared read-only reference model when multiple coding agents track the same external platforms; keep `TechTopic` and `SyncCodeLinks` inside each agent's own coding model.

### Seam Stub `Codebase` & Pairing

- `Codebase` in `.adm/model.adm` is a **minimal seam stub** included only so the bundle validates standalone.
- If your model already declares a repository Entity, **discard the `Codebase` stub**, point `TechTopic.code_links.codebase` at your existing repository Entity, keep `SyncCodeLinks` as a Model Policy (so it governs edits across both Entities automatically), and update `CODEBASE_ENTITY` in `.adm/scripts/code-links.py` if its name differs.
- If your model links **multiple** decision Entities to code (for example, both `DesignDecision` and `JudgmentRule`), add all of them to `LINKED_ENTITIES` in `.adm/scripts/code-links.py` and optionally expose `for-file` and `verify-links` as methods on your repository Entity instead.
- When working in isolated git worktrees, pass the active worktree directory to `adm run TechTopic.for-file <codebase-id> --diff <base-branch> <worktree-path>` and `adm run TechTopic.verify-links <codebase-id> <worktree-path>` before merging.

### Domain Terminology & Media Choices

- Translate `.adm/model.adm` into the user's domain language and rename Entities to fit your work (e.g., `ExternalSystem` → `SourceSite` / `UpstreamAPI`, `Observation` → `SiteFact`, `TechTopic` → `AdapterDecision`). Update the top-level constants in `.adm/scripts/code-links.py` to match any renamed Entity or field.
- **Media tuning**:
  - `Observation`: Keep `yaml` for tens of human-edited cards; switch to `jsonl` if hundreds of fine-grained facts accumulate or are batch-verified.
  - `TechTopic`: Keep `markdown` so problem framing, rationale, rejected alternatives, and re-check triggers read cleanly as prose.

### Code-Link Direction Choice

- **Model → Code (bundle default)**: Best when active technical topics number in the dozens; keeps code clean of model identifiers and verifies paths, symbols, `@label` comments, and tests via `.adm/scripts/code-links.py`.
- **Code → Model (high-volume citation variant)**: When hundreds of granular facts are cited directly across parsers or scrapers, you may slim down or omit `TechTopic` and replace `code-links.py` with a checker that validates cited `Observation` IDs in code against `adm export Observation`.

### Optional Elements to Omit When Unused

- **No public source clones**: If you only track closed APIs or websites, delete `ExternalSystem.repo` and both clone policies (`InspectLatestCode`, `SlimReadOnlyClone`).
- **No recurring live probes**: If observations come solely from docs or source reads, omit `service observe` and `.adm/skills/observe/`. All standing rules remain intact in `.adm/model.adm`.
- **No host adapter needed**: This bundle is host-neutral; no separate `adapters/` guide is required.

## 4. Contents

| Path | Role |
|---|---|
| `.adm/model.adm` | Host-neutral `external-fact-driven-coding` model declaring `ExternalSystem`, `Observation`, `TechTopic`, seam stub `Codebase`, standing policies, `spec Active`, `for-file`/`verify-links` ops, and `service observe`. |
| `.adm/scripts/code-links.py` | Zero-dependency Python 3 script implementing multi-path and `--diff` `for-file` lookup and `verify` checks (paths, globs, `#symbol`, `@label`, orphan `@label`, and `verified_by`). |
| `.adm/skills/observe/SKILL.md` | Optional skill for isolated external probing, `Observation` updates, and dependent `TechTopic`/code reconciliation. |
| `bundle.yaml` | Distribution manifest (`name`, `description`, SemVer `version`, compatible `adm` range, license, tags). |
| `CHANGELOG.md` | Release history and semantic change notes. |
| `LICENSE` | MIT license text included for standalone archive distribution. |
| `examples/adm_instances/` | Reference example instances (`Codebase`, `ExternalSystem`, `Observation`, `TechTopic`) kept outside `adm_instances/`—inspect for shape only; never copy directly as settled facts. |
