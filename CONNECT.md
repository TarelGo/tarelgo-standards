# CONNECT — Service Connections

Version 1.0.0 — 2026-12-18 — Status: stable
Standard ID: TGS-2 (wave 1 — data bundles)
Bundle format tag: `tarelgo-connect/1.0` — Schema: [`schemas/connect.schema.json`](schemas/connect.schema.json)

## 1. Purpose

CONNECT is a provider-agnostic JSON format that describes one outbound service
connection: who provides the service, how to authenticate, where it lives, how
fast it may be called, which capabilities it offers, and where to fall back
when it fails. A connect file is a declaration, not a credential store — it
never contains secrets, only the names of the secrets it needs, so it is safe
to commit, share and review.

Orchestrators use connects to:

- register services once and reuse them across many trails;
- enforce host whitelists, timeouts and daily quotas mechanically;
- swap providers per region through PROFILE without touching trails.

## 2. Relationship to the other standards and to MCP / Agent Skills

TarelGo publishes its bundle standards in wave 1 — three data-bundle
formats, each recognized by its format tag:

| Standard | Format tag | Covers |
|---|---|---|
| TRAIL ([TRAIL.md](TRAIL.md)) | `tarelgo-trail/1.0` | scenario graphs |
| CONNECT (this document) | `tarelgo-connect/1.0` | provider-agnostic outbound service connections |
| PROFILE ([PROFILE.md](PROFILE.md)) | `tarelgo-profile/1.0` | compatibility profiles: region, locale, policy |

CONNECT does NOT compete with MCP or with Agent Skills; it covers ground
those standards do not:

- **MCP** standardizes tool transport. A connect with provider type `mcp`
  points at an MCP server, and the connect still owns the operational policy
  around it — endpoint timeouts, rate limits, fallback chains, regional
  activation — which MCP does not specify.
- **Agent Skills** (and the TarelGo Skill Pack, format tag
  `tarelgo-skill/1.0`, standardized in wave 2 as TGS-4) package instructions
  and knowledge. Connects carry no instructions; they describe services,
  not behavior.
- Within the TarelGo triad: PROFILE selects which connects are active, and
  TRAIL action nodes invoke connect operations by connect id and capability.

## 3. Format

Every connect is a single JSON object. Its first field is the format tag:
`"format": "tarelgo-connect/1.0"`. The format tag makes a TarelGo bundle
recognizable by people, tools and importers — before any parsing logic runs,
a reader knows whose standard the file speaks and which wire contract applies.

### 3.1 Minimal example

```json
{
  "format": "tarelgo-connect/1.0",
  "id": "openstreetmap",
  "name": "OpenStreetMap Nominatim",
  "version": "1.0.0",
  "provider": { "name": "OpenStreetMap", "type": "http" },
  "auth": { "type": "none", "refresh": false },
  "endpoint": { "base_url": "https://nominatim.openstreetmap.org", "timeout_sec": 15 },
  "rate_limits": { "rpm": 60, "rpd": 8000, "burst": 10 },
  "capabilities": ["places.search"],
  "fallback": []
}
```

### 3.2 Top-level fields

| Field | Type | Required | Description |
|---|---|---|---|
| `format` | string | yes | MUST be exactly `tarelgo-connect/1.0` (schema `const`). |
| `id` | string | yes | Lowercase-hyphen id, `^[a-z][a-z0-9-]{1,31}$`, referenced by trails and profiles. |
| `name` | string | yes | Human-readable name, 1–120 characters. |
| `version` | string | yes | Semver of this declaration. |
| `provider` | object | yes | See 3.3. |
| `auth` | object | yes | See 3.4. |
| `endpoint` | object | yes | See 3.5. |
| `rate_limits` | object | yes | See 3.6. |
| `capabilities` | array | yes | 1–64 items, see 3.7. |
| `fallback` | array | no | Ordered fallback chain, see 3.8. |
| `profile_tags` | array | no | Unique subset of `global`, `ru`, `cn`. |
| `secret_refs` | array | no | Up to 16 secret NAMES, see 3.9. |
| `schema_in`, `schema_out` | object | no | Embedded JSON Schema, see 3.10. |

### 3.3 `provider`

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | yes | Provider name, 1–120 characters. |
| `type` | string | yes | One of `http`, `smtp`, `sip`, `blockchain`, `mcp`. |

### 3.4 `auth`

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | string | yes | One of `api_key`, `oauth2`, `token`, `none`. |
| `scopes` | array | no | Up to 32 unique scope strings (least privilege). |
| `refresh` | boolean | yes | Whether the orchestrator rotates the credential. |

### 3.5 `endpoint`

| Field | Type | Required | Description |
|---|---|---|---|
| `base_url` | string | yes | Absolute base URI, up to 2048 characters. |
| `timeout_sec` | integer | yes | 1–600 seconds. |

### 3.6 `rate_limits`

| Field | Type | Required | Description |
|---|---|---|---|
| `rpm` | integer | yes | Requests per minute, at least 1. |
| `rpd` | integer | yes | Requests per day, at least 1. |
| `burst` | integer | yes | Allowed burst size, at least 1. |

### 3.7 `capabilities`

Array of 1–64 unique strings, each matching `^[a-z_]+\.[a-z_]+$` — for
example `message.send`, `content.publish`, `places.search`, `mail.list`.
Capability strings MUST come from the kernel capability registry (R3).

### 3.8 `fallback`

Ordered array of `{ "id": string, "note": string }` entries. The orchestrator
tries the connect itself first, then the chain in order. `id` names another
connect; `note` (1–200 characters) records when to use the entry. The chain
MUST be acyclic and MUST NOT reference the connect itself (R4).

### 3.9 `secret_refs`

Array of up to 16 unique secret NAMES matching `^[a-z0-9_]{1,32}$` — for
example `yandex_maps_api_key`. These are names, never values: the values live
in the orchestrator's secret store (R1, R2).

### 3.10 `schema_in` / `schema_out`

Optional embedded JSON Schema (Draft 2020-12) objects describing the input
and output of the connect's primary operation. They are data for the
orchestrator's own validation; this standard does not recurse into them.

## 4. Validation rules

The key words MUST, SHOULD and MAY are to be interpreted as described in
RFC 2119. The JSON Schema enforces the structural parts of the contract: the
format tag, enums, patterns, required fields and size bounds. The rules below
are normative.

- **R1 — no secrets in the file.** A connect file MUST NOT contain API keys,
  tokens, passwords or connection strings. Secrets are referenced by NAME
  only, through `secret_refs`. A connect file MUST be safe to commit to a
  public repository.
- **R2 — credentials live elsewhere.** The file carries no credentials:
  `auth.type` declares HOW to authenticate; the secret itself lives in the
  orchestrator's secret store (in the reference implementation, keys are
  stored Fernet-encrypted). `auth.refresh` declares who rotates it.
- **R3 — registered capabilities.** Capability strings MUST come from the
  kernel capability registry; ad-hoc capability names outside the registry
  are invalid.
- **R4 — fallback hygiene.** `fallback` chains MUST be acyclic and MUST NOT
  self-reference.

### 4.1 What the schema cannot check

- R4 acyclicity and self-reference (the schema sees only strings);
- whether a capability string is actually registered (R3);
- whether `secret_refs` names exist in the secret store;
- whether `endpoint.base_url` is inside the orchestrator's host whitelist.

The orchestrator MUST check these at registration time.

## 5. Versioning

- The format tag `tarelgo-connect/1.0` is the wire contract. It changes only
  for breaking changes; any 1.x orchestrator MUST be able to import any 1.x
  connect.
- `version` is the revision of this declaration, following semver.

## 6. Reference implementation: TarelGo AIA v0.9.x

The reference implementation is the kernel of
[TarelGo AIA v0.9.x](https://github.com/TarelGo/tarelgo-aia). Its Connects
page manages outbound service connections: a per-connect domain whitelist,
API keys stored Fernet-encrypted in the kernel's secret store, and daily
quotas enforced at call time. The kernel capability registry is the source of
valid `capabilities` strings; `rate_limits` maps onto the kernel's quota
counters (rpm/rpd/burst); `fallback` entries resolve against other registered
connects.

## 7. License

This specification is published under the MIT license; see
[LICENSE](LICENSE).
