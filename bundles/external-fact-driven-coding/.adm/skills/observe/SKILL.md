---
name: observe
description: Probe an external system to verify first-hand behavior, record or refresh an Observation, and reconcile dependent TechTopics and code links. Use when checking a new external behavior, re-verifying stale observations after an upstream release or page change, or investigating behavior that diverges from recorded observations.
---

# Probe External Behavior

Use this procedure to turn live probes, documentation checks, or upstream source reads into settled `Observation` instances and reconcile any affected `TechTopic` records and linked code.

> When adapting this bundle to renamed Entities, update `ExternalSystem`, `Observation`, and `TechTopic` references below and document any domain-specific probing scripts in the final section.

## Procedure

1. **Check existing observations first**:
   - For a new question, run `adm search Observation --where system = ExternalSystem/<id>` to avoid duplicating an existing fact.
   - For a re-check, identify `Observation` records whose `verified` date, commit, or version predates the upstream change.
   - If the target `ExternalSystem` has a local clone (`repo`), refresh it per `InspectLatestCode` and `SlimReadOnlyClone` before reading source.
2. **Verify safely in an isolated environment**:
   - Prefer reproducible evidence already at hand (official docs, public upstream source, captured raw responses) before sending live probes.
   - When a live probe is needed, evaluate risk first (rate limits, blocks, billing, side effects) and run minimal requests in an isolated environment (temporary directory, sandbox/test account, or read-only requests) without mutating global user configuration or production state.
   - If verifying a behavior would require mutating global or production state, do not run it—record the measurement constraint instead.
3. **Record only settled first-hand facts**:
   - Follow `Observation`'s identity rule: if re-verification confirms the same behavior, update `verified` only; if behavior changed, replace both `claim` and `verified`.
   - Keep speculation, historical check logs, and workaround ideas out of `Observation`—design choices belong in `TechTopic`.
   - Never write secrets, tokens, or personal data into `Observation` fields or probe logs.
4. **Reconcile dependent topics and code**:
   - Run `adm search TechTopic --ref-to Observation/<id>` to find every `TechTopic` relying on the changed fact.
   - If the updated fact invalidates an assumption or workaround, reconsider the requirement line (`RequirementLine`), update affected `TechTopic` records and linked code/tests, and verify links per `SyncCodeLinks`.

## Probing Scripts (Optional)

If repeated probing over a channel (HTTP, CLI, browser, MCP, etc.) stabilizes into a mechanical step, keep one thin script per channel under `.adm/skills/observe/scripts/`:

- Extend an existing channel script with a subcommand or flag rather than adding one-off scripts.
- Document every script's exact command, arguments, required environment variable names (never values), and output format here; do not leave undocumented scripts in `scripts/`.
- Read credentials from environment variables only; never hardcode or echo secrets.
