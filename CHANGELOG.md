# Changelog

All notable changes to the TarelGo open standards are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versions are
collection releases, while each standard carries its own format tag.

## [1.1.0] — 2026-12-18

**Wave 2 — trust & doors.** Three new standards, all extracted from the
shipped reference implementation
[TarelGo AIA 0.9.99](https://github.com/TarelGo/tarelgo-aia).

### Added

- **TGS-4 — TarelGo Skill Pack** (`tarelgo-skill/1.0`): signed, data-only
  skill bundles for AI agents, plus the signed distribution artifact
  `tarelgo-artifact/1.0` (`.tskill`): canonical manifest, detached Ed25519
  signature, quarantine-and-review trust pipeline.
- **TGS-5 — TarelGo Agent Door** (`tarelgo-agent-door/1.0`): how an external
  AI agent authenticates and operates a host orchestrator — OAuth 2.1 with
  PKCE (S256 only), human-admin consent, one-scope-per-door catalogue, daily
  caps, discovery document at `/.well-known/tarelgo-door.json`.
- **TGS-6 — TarelGo Ingest** (`tarelgo-ingest/1.0`): one public, token-gated
  webhook door for inbound platform events — status-code contract, opaque
  errors with correlation refs, body and daily caps, payload-signing
  conventions (platform-native or `X-TarelGo-Ingest-Signature`).
- JSON Schema definitions for every new structured format (`schemas/`).
- Reference signing/verification tools (`tools/tskill_sign.py`,
  `tools/tskill_verify.py`) and a reproducible test vector with a published
  example key (`test-vectors/skill-pack/`, TEST ONLY).
- `TGS-<N>` numbering and the two-wave structure in GOVERNANCE.md.
- `registry/formats.yaml` now indexes all six standards, the agent-door
  scope catalogue and the vendor media types.
- Cross-conformance proof: the wave-2 example artifact verifies inside the
  TarelGo AIA kernel (`skills.inspect_skill_artifact`).

## [1.0.0] — 2026-12-18

**Wave 1 — data bundles.** Initial publication of the three open bundle
standards (dependency-free JSON, Draft 2020-12 schemas, worked examples,
`validate.sh`).

### Added

- **TGS-1 — TRAIL** (`tarelgo-trail/1.0`): an agent scenario as a directed
  graph of nodes and edges (actions, conditions, human approvals,
  transforms, ends) — data, not code.
- **TGS-2 — CONNECT** (`tarelgo-connect/1.0`): one outbound service
  connection — provider, auth method, endpoint, rate limits, capabilities,
  fallback chain, secret NAMES (never secrets).
- **TGS-3 — PROFILE** (`tarelgo-profile/1.0`): compatibility profile —
  region preset, locale, timezone, currency, active connects and adapters,
  fallback policy.
