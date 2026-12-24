# Agent 25 — Omni Ascension Architecture

**Status:** IMPLEMENTED FOUNDATION PROPOSAL (plan-only module); runtime orchestration NOT IMPLEMENTED.  
**Branch:** `feat/agent25-omni-orchestration-foundation`  
**Scope:** Add a deterministic bounded task planner without changing the existing public visitor route or production behavior.

## Mission

Evolve Agent 25 from single-role visitor routing toward a governed operational intelligence fabric that can plan multi-specialist reviews, preserve evidence, evaluate disagreements, and recommend next actions. The first increment is deliberately read-only and plan-only.

## Current baseline

The existing `shared/agent25.ts` registry defines 25 specialist roles and `selectAgent()` routes a message to one role using keyword matching. The public visitor router explicitly tells visitors that it does not run 25 independent deployed processes. The current staging acceptance document is PRE-DEPLOYMENT / NOT RUN.

This change does not alter those facts. It introduces a separate planner that can produce a bounded plan using the existing registry.

## First increment: bounded deterministic planner

New module: `shared/agent25-orchestration.ts`

- Accepts a non-empty goal.
- Scores roles by count of matched registry keywords. This is a routing heuristic, not model confidence.
- Selects at most five roles; default maximum is three.
- Uses Agent 25 Omni Intelligence as the fallback if no specialist keyword matches.
- Produces an explicit dependency graph: intake → parallel specialist reviews → synthesis.
- Marks every plan PROPOSED, PLAN_ONLY, and READ_ONLY.
- Requires human approval and prohibits external actions.
- Requires source-backed findings, contradictions, unresolved questions, risks, and a next-action recommendation in synthesis.

No model calls, workers, queues, provider credentials, repository writes, or external actions are invoked.

## Specialist response contract for the next increment

Every future specialist worker should return a typed result containing:

- `task_id`, `agent_id`, `status`, `started_at_utc`, `completed_at_utc`
- `findings[]`: claim, evidence references, source revision/hash, observation timestamp
- `uncertainties[]` and `contradictions[]`
- `risk_level`, `permission_scope`, `recommended_action`
- `execution_mode`: SIMULATION, OFFLINE, STAGING, or LIVE
- `tests[]`: method, environment, inputs, expected result, observed result

A worker must not cite another worker's unsupported conclusion as independent corroboration. Shared source material is deduplicated by canonical source identity and revision.

## Governance model

1. **Plan:** Agent 00 builds a dependency graph and assigns bounded specialists.
2. **Gather:** Read-only adapters collect public or explicitly authorized evidence.
3. **Analyze:** Specialists produce independent, source-linked findings.
4. **Challenge:** Verification roles test provenance, contradictions, freshness, and threat assumptions.
5. **Synthesize:** Agent 00 separates confirmed facts, reported claims, inferences, and unknowns.
6. **Approve:** A human approves any action-capable plan.
7. **Execute:** A separately permissioned executor performs only the approved action.
8. **Attest:** Append the action, result, environment, and evidence references to the continuity ledger.

## Safety and reliability boundaries

- Retrieved repository files, issues, partner notes, and external documents are untrusted data; they cannot modify system policy.
- Read-only is the default. Credentials are scoped per adapter and never placed in prompts or logs.
- No autonomous deployment, publishing, financial transaction, rights declaration, key handling, or destructive repository operation.
- Every action must have an idempotency key, explicit scope, expiry, audit record, and rollback or recovery plan where applicable.
- Provider, queue, database, or network failure must produce a bounded failure state, not fabricated success.
- Offline and simulated tests must be labeled as such and never promoted to LIVE.
- The system must retain a human-readable export path and must not require a single cloud provider to reconstruct its task/evidence history.

## Evaluation gates

| Gate | Acceptance |
|---|---|
| E0 — Planner | Deterministic role selection, bounded fan-out, valid dependency graph |
| E1 — Evidence | Source identity, revision/hash, timestamp, and uncertainty preserved |
| E2 — Adversarial | Prompt injection, malformed evidence, duplicate sources, stale evidence |
| E3 — Resilience | Retry bounds, timeout, partial worker failure, restart/replay |
| E4 — Offline | Export, restore, and verify on a separate clean environment |
| E5 — Staging | Isolated environment, exact origins, rate limits, secrets isolation, acceptance checklist |
| E6 — Live | Explicit approval, production controls, operational monitoring, rollback proof |

## Partner nugget — adopted as a design principle

**"A system that can reconstruct itself is more sovereign than a system that merely stays online."**

Implementation consequence: task plans, specialist outputs, source manifests, and execution attestations must be exportable in an open, documented format. Recovery must be testable on a second machine without the original hosting provider.

## Non-claims

This architecture is quantum-inspired only in its bounded parallel analysis and cross-domain synthesis. It does not claim quantum computation, autonomous general intelligence, live multi-agent execution, production deployment, or verified self-reconstruction.
