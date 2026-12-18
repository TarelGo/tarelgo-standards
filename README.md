# TarelGo Standards

**Open standards for the agentic web — signed, verified and shipped as code.**

TarelGo Standards is a small, dependency-free set of **six open standards in
two waves**. Every bundle self-identifies with a `format` tag
(`tarelgo-trail/1.0`, `tarelgo-connect/1.0`, `tarelgo-profile/1.0`,
`tarelgo-skill/1.0`, `tarelgo-artifact/1.0`, `tarelgo-agent-door/1.0`,
`tarelgo-ingest/1.0`), so people, tools and importers recognize a TarelGo
standard file at first glance — before any parsing logic runs.

- **Wave 1 — data bundles (TGS-1..3).** Provider-agnostic JSON formats an
  orchestrator imports, exports, diffs and reviews: scenario graphs, service
  connections, compatibility profiles.
- **Wave 2 — trust & doors (TGS-4..6).** How signed skills travel between
  instances, how an external AI agent authenticates to a host, and how
  platforms push events in.

Every standard here was extracted from working, tested code in
[TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) — a featherweight
self-hosted orchestrator for a personal pride of AI agents. Nothing here is
vaporware: each format tag is enforced by a shipped kernel today, and the
examples in this repo verify with the tools shipped alongside them.

> **Trails are data. Skills are signed. Doors are scoped. Webhooks are gated.**

Part of the **TarelGo** ecosystem — [tarelgo.com](https://tarelgo.com)

---

## The standards

| ID | Standard | Format tag(s) | Covers | Spec | Schema |
|----|----------|---------------|--------|------|--------|
| **TGS-1** | TRAIL | `tarelgo-trail/1.0` | An agent scenario as a directed graph: nodes and edges (actions, conditions, human approvals, transforms, ends) — data, not code | [TRAIL.md](TRAIL.md) | [trail.schema.json](schemas/trail.schema.json) |
| **TGS-2** | CONNECT | `tarelgo-connect/1.0` | One outbound service connection: provider, auth method, endpoint, rate limits, capabilities, fallback chain, secret NAMES | [CONNECT.md](CONNECT.md) | [connect.schema.json](schemas/connect.schema.json) |
| **TGS-3** | PROFILE | `tarelgo-profile/1.0` | Compatibility profile: region preset, locale, timezone, currency, active connects/adapters, fallback policy | [PROFILE.md](PROFILE.md) | [profile.schema.json](schemas/profile.schema.json) |
| **TGS-4** | Skill Pack | `tarelgo-skill/1.0` · `tarelgo-artifact/1.0` | Signed data-only skill bundles (SKILL.md + resources, never executables) that travel as `.tskill` artifacts with a detached Ed25519 signature and a quarantine-and-review trust pipeline | [TGS-4](standards/TGS-4-tarelgo-skill-pack.md) | [skill-*](schemas/) |
| **TGS-5** | Agent Door | `tarelgo-agent-door/1.0` | How an external AI agent operates a host: OAuth 2.1 + PKCE (S256 only), human-admin consent, one scope per door, per-client daily caps, discovery at `/.well-known/tarelgo-door.json` | [TGS-5](standards/TGS-5-tarelgo-agent-door.md) | [agent-door-discovery](schemas/agent-door-discovery.schema.json) |
| **TGS-6** | Ingest | `tarelgo-ingest/1.0` | One public, token-gated webhook door for inbound platform events: strict status-code contract, opaque errors with correlation refs, body and daily caps, HMAC payload signatures | [TGS-6](standards/TGS-6-tarelgo-ingest.md) | [ingest-door](schemas/ingest-door.schema.json) |

## How it all composes

Wave 1 formats describe **what the agent does and with which services**:

```
PROFILE (tarelgo-profile/1.0)      "which region, which services"
    │  selects
    ▼
CONNECT (tarelgo-connect/1.0)      "how to reach one service"
    │  invoked by
    ▼
TRAIL (tarelgo-trail/1.0)          "what the agent does, step by step"
```

Wave 2 formats make it all **movable and reachable**:

```
SKILL PACK (tarelgo-skill/1.0)     "how the agent should behave"
    │  travels as .tskill, verified by
    ▼
AGENT DOOR (tarelgo-agent-door/1.0)  "how agents log in and operate the host"
                                      └─ ingest (tarelgo-ingest/1.0) —
                                         "how platforms push events back in"
```

A trail MAY call an MCP-exposed tool through a connect of provider type
`mcp`; skills can be executed inside trail steps; an external agent that
logs in through the agent door may submit trails, answer HITL approvals and
import signed skills. No overlap of scope anywhere.

## Non-goals

- **Tool transport.** TRAIL and CONNECT define no wire protocol — tool
  transport is MCP; a connect with provider type `mcp` points at an MCP
  server and wraps it with operational policy (timeouts, quotas, fallback).
- **Secrets.** CONNECT carries secret NAMES, never secrets. TGS-4 artifacts
  carry public keys, never private material.
- **Executables.** Every distribution format here is data-only. A conforming
  host rejects executables everywhere.

## Repository layout

```
tarelgo-standards/
├── README.md            this file
├── GOVERNANCE.md        standards process: states, numbering, versioning
├── CONTRIBUTING.md      how to propose changes; local checks
├── CHANGELOG.md         collection releases (1.0.0 wave 1, 1.1.0 wave 2)
├── LICENSE              MIT
├── TRAIL.md             TGS-1 spec (wave 1)
├── CONNECT.md           TGS-2 spec (wave 1)
├── PROFILE.md           TGS-3 spec (wave 1)
├── standards/           TGS-4/5/6 specs (wave 2)
├── schemas/             JSON Schema (Draft 2020-12) for every standard
├── examples/            wave-1 bundles (flat) + wave-2 dirs (skill-pack/,
│                        agent-door/, ingest/)
├── tools/               reference TGS-4 signer/verifier + requirements.txt
├── test-vectors/        reproducible TGS-4 test vector (published example key)
├── registry/            machine-readable registry of tags, scopes, media types
├── validate.sh          validates all wave-1 examples against the schemas
└── INSTRUCTIONS-GITHUB.md  как опубликовать репозиторий (Russian)
```

## How to import into TarelGo AIA

The reference implementation of all six standards is the kernel of
[TarelGo AIA v0.9.x](https://github.com/TarelGo/tarelgo-aia):

- **TRAIL** bundles import as action trees: the kernel tree validator runs
  the semantic checks, then the graph executes through the kernel's
  action-tree operators (`THEN`, `AND`, `OR`, `XOR`, `IF`, `ELSE`, `NOT`,
  `NOR`, `NAND`), with `hitl` nodes mapped to `wait_approval` (Telegram,
  Discord, email, panel channels; fail-safe reject).
- **CONNECT** bundles import into the kernel's Connects page: the
  `endpoint.base_url` host goes into the domain whitelist, `secret_refs` are
  bound to API keys stored Fernet-encrypted in the kernel's secret store,
  and `rate_limits` arm the daily quota counters.
- **PROFILE** bundles import as region presets that select which connects
  and adapters are active and which fallback policy the kernel enforces.
- **SKILL PACK** bundles install through `aia/skills.py` (folder import,
  inbox drop or the `skills:install` API door): signature gate → pinned
  publisher → `verified`, otherwise → `quarantined` for human review.
  Export goes through `export_skill` / `GET /api/v1/skills/{name}/artifact`.
- **AGENT DOOR** is `aia/oauth.py` + the `/api/v1` doors; the discovery
  document is served at `/.well-known/tarelgo-door.json`.
- **INGEST** is the public `/ingest/<source>` door (`aia/web/routes_ingest.py`);
  platform handlers are plugins (`tarelgo-github`, `webhook-hub`, adapters).

## Validation

```bash
# wave 1 — every example bundle against its schema
./validate.sh                     # needs python3 + jsonschema

# wave 2 — schemas, examples, signed artifact and rebuild determinism
python3 validate.py               # needs python3 + jsonschema (+ pyyaml)

# verify the signed TGS-4 example artifact against the published test key
pip install -r tools/requirements.txt
python tools/tskill_verify.py examples/skill-pack/hello-tarelgo-v1.0.0.tskill \
    --pin tarelgo-examples="$(cat test-vectors/skill-pack/public-key.b64)"
#    -> verdict=verified
```

`validate.sh` prints one line per wave-1 example (`OK <file>` / `FAIL
<file>`); `validate.py` checks every schema in `schemas/`, every example and
vector, the signature chain and the registry.

Note on wave-1 examples: the shipped example files are an **illustrative
subset**. Profiles MAY reference connect ids (e.g. `openstreetmap`,
`amap-places`, `wechat-pay`) whose connect files are not shipped here; the
`openstreetmap` connect is shown inline in CONNECT.md. In a real deployment
every referenced id MUST exist in the orchestrator's registry.

## Implementations

| Standard | Implementation | Since | Modules |
|----------|----------------|-------|---------|
| TGS-1..3 | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) | 0.9.x | kernel Connects/Trails/Profiles import |
| TGS-4 | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) | 0.9.99 | `aia/skills.py`, shipped bundle `skills/tarelgo-aia-remote` |
| TGS-5 | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) | 0.9.99 | `aia/oauth.py`, `aia/web/routes_api.py`, `aia/web/routes_oauth.py` |
| TGS-6 | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) | 0.5.0 (door) / 0.9.99 (brand) | `aia/web/routes_ingest.py`, plugins `tarelgo-github`, `webhook-hub` |

Want your implementation listed? Open a PR editing this table and
`registry/formats.yaml`.

## Registry of capabilities

Capability strings (`message.send`, `content.publish`, `places.search`,
`mail.list`, ...) are registered in the kernel capability registry of
TarelGo AIA; CONNECT `capabilities` entries and TRAIL `op` names MUST use
registered strings. The agent-door scope catalogue lives in
[registry/formats.yaml](registry/formats.yaml).

## Conformance

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY in the specs follow
RFC 2119. A conformance claim is reproducible from this repository alone:
validate examples against `schemas/`, run `tools/tskill_verify.py` and
`validate.py`, compare behavior with the reference implementation. See
[GOVERNANCE.md](GOVERNANCE.md) for how standards evolve.

## License

MIT — the spec texts, the JSON Schemas, the tools and the examples are all
published under the MIT license; see [LICENSE](LICENSE).
