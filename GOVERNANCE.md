# TarelGo Standards — Governance

This document defines how the TarelGo open standards are numbered, versioned,
changed and retired. It is normative for every document in `standards/`.

**Steward:** TarelGo Development — <https://tarelgo.com>

## Principles

1. **Standards describe shipped code.** A standard is extracted from a working
   reference implementation, never written ahead of it as wishful prose. Every
   normative statement in a TGS document must be reproducible against the
   reference implementation listed in its *Reference implementation* section.
2. **The kernel is sacred.** A standard never requires weakening the security
   posture of a conforming host. Security considerations sections are
   normative: where a spec says a host MUST refuse something, there is no
   conforming shortcut.
3. **Formats self-identify.** Every artifact a standard defines carries its
   format tag in-band (a `format:` field, a manifest constant, a JSON body
   field). A person or a tool that opens any TarelGo artifact immediately
   sees which standard speaks through it.
4. **Data, not code.** Wherever a standard defines a distribution format for
   AI agents (skills, prompts, references), that format carries data only.
   Executables are out of scope and conforming hosts MUST reject them.

## Standards IDs

Standards are numbered `TGS-<N>` (`TGS` = *TarelGo Standard*) in order of
publication. Numbers are never reused; withdrawn standards keep their number
and move to state `Deprecated`. The standards ship in waves:

- **Wave 1 — data bundles** (TGS-1..3): provider-agnostic JSON formats an
  orchestrator imports, exports, diffs and reviews.
- **Wave 2 — trust & doors** (TGS-4..6): how signed skills travel between
  instances, how external agents authenticate to a host, and how platforms
  push events in.

| ID    | Wave | Title                | Format tag(s)                                   | State |
|-------|------|----------------------|-------------------------------------------------|-------|
| TGS-1 | 1    | TRAIL — Action Trails     | `tarelgo-trail/1.0`      | Active |
| TGS-2 | 1    | CONNECT — Service Connections | `tarelgo-connect/1.0` | Active |
| TGS-3 | 1    | PROFILE — Compatibility Profiles | `tarelgo-profile/1.0` | Active |
| TGS-4 | 2    | TarelGo Skill Pack   | `tarelgo-skill/1.0`, `tarelgo-artifact/1.0`     | Active |
| TGS-5 | 2    | TarelGo Agent Door   | `tarelgo-agent-door/1.0`                        | Active |
| TGS-6 | 2    | TarelGo Ingest       | `tarelgo-ingest/1.0`                            | Active |

## States

| State       | Meaning |
|-------------|---------|
| `Draft`     | Under discussion; the document is not yet backed by a shipped reference implementation. |
| `Active`    | Backed by a shipped, tested reference implementation. Implementers may claim conformance. |
| `Deprecated`| Superseded. The format tag is closed; new deployments MUST NOT adopt it. Implementations SHOULD keep reading deprecated tags for a grace period of 12 months. |

## Format tags and versioning

Every standard names at least one **format tag**:

```
tarelgo-<name>/<major>.<minor>        e.g. tarelgo-skill/1.0
```

Rules inside one tag:

- Additive changes that only add OPTIONAL fields or relax MAY-level rules are
  allowed and do not change the tag. Implementations MUST ignore unknown
  fields where the spec marks a structure as extensible.
- MUST- and MUST-NOT-level rules are immutable inside a tag. If a rule has to
  change, the tag changes.
- A breaking change (removed field, changed semantics, stricter validation)
  bumps the **major** part: `tarelgo-skill/2.0`. The old tag moves to
  `Deprecated` with a 12-month reading grace period.
- A compatible extension (new optional field, new endpoint, new scope) may
  bump the **minor** part after review; adopting it is optional for
  implementations.

## Change process

1. **Issue.** Open a GitHub issue describing the gap against the current
   text and the current reference implementation.
2. **Pull request.** Every normative change ships with:
   - the updated `standards/TGS-N-*.md`;
   - the updated `schemas/*.json` (if any) with examples revalidated;
   - a reference-implementation proof (a commit, a test, or a runnable
     transcript) demonstrating the new behavior in shipped code.
3. **Review.** The steward reviews for consistency with the principles above.
   Two eyes on every normative change — the author plus the steward.
4. **Registry.** If a format tag, scope, media type or status changed, the
   same PR updates `registry/formats.yaml`.

## Conformance

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be
interpreted as described in RFC 2119 / RFC 8174.

A conformance claim is credible only when it can be reproduced with this
repository alone: validate the example artifacts against `schemas/`, run
`tools/tgs1_verify.py` against the signed examples, and diff behavior against
the reference implementation.

## Registry

`registry/formats.yaml` is the machine-readable index of every format tag,
scope catalogue and media type the standards define. It is updated in the
same pull request that changes a standard; it is never edited out of band.
