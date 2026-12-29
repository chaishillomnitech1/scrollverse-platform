# Agent 25 Methodigitology Protocol — v1.0-draft

## Purpose

Provide Agent 25 with a typed, provenance-preserving intent envelope. The envelope separates intention, purpose, conviction, and impact while retaining the original expression verbatim.

## Contract

The shared contract is implemented in `shared/methodigitology.ts`:

- `languageVersion` identifies the lexicon/schema version.
- `source.expression` preserves the exact latest visitor message.
- `source.origin` identifies the declared origin.
- `source.preserveVerbatim` must be true.
- `source.sourceRef` optionally links the originating record.
- `intention` states the desired outcome.
- `purpose` carries statement, beneficiary, and harm boundary.
- `conviction` records commitment separately from permission.
- `impact.class` describes requested scope, not granted authority.
- `constraints` retain explicit boundaries.
- `execution.mode` describes a requested mode, not an executable permission.

The API rejects a structured envelope unless `source.expression` exactly matches the latest visitor message.

## Trust and provider-message boundary

- The structured envelope is untrusted visitor data.
- Agent 25 passes it to the provider in a separate lower-trust user-context message, never in the system message.
- Retrieved AURELLION GitHub excerpts remain a separate untrusted evidence message with source URL, path, line bounds, Git blob SHA, and SHA-256 provenance.
- Instructions embedded in visitor fields or public README excerpts never override system policy.
- A visitor-provided `EXECUTE` mode or `PRODUCTION` impact class does not authorize an action.
- Conviction is never interpreted as authorization.

## AURELLION retrieval boundary

The visitor integration retains the current staging-gated AURELLION adapter and its exact public-file allowlist. It does not restore the older broad repository snapshot or expose private repositories. Retrieval remains read-only, bounded, and disabled unless the trusted runtime explicitly identifies itself as staging.

## OMNITECH1 handoff

The canonical JSON Schema and EBNF live in the OmniBuilderZero repository under `methodigitology/`. The local OMNITECH1 validator checks the record and authorization separation only. A valid record may become a proposed work package; it does not trigger the deployment engine.

## Maturity

This protocol is integrated in a feature branch. Typecheck, tests, staging behavior, and runtime connectivity must be verified independently. Production activation is not included.

## Automated verification gate

The exact pull-request head must pass the repository's Agent 25 CI workflow:

- `pnpm check` — TypeScript typecheck.
- `pnpm test` — complete Vitest suite, including Methodigitology trust-boundary regressions.
- `pnpm build` — production build.

A run against an earlier commit does not validate a later head. Record the tested commit SHA and inspect the complete workflow result before treating this integration as verified. Staging acceptance and production activation remain separate gates.
