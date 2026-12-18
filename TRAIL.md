# TRAIL — Action Trails

Version 1.0.0 — 2026-12-18 — Status: stable
Standard ID: TGS-1 (wave 1 — data bundles)
Bundle format tag: `tarelgo-trail/1.0` — Schema: [`schemas/trail.schema.json`](schemas/trail.schema.json)

## 1. Purpose

TRAIL is a provider-agnostic JSON format that describes an agent scenario as a
directed graph: a set of nodes (steps) connected by edges (transitions) that
any orchestrator can import, export, diff, review and execute. A trail is
data, not code — it carries no executable logic, only a declarative
description of what may happen, in which order, and under which guard.

Orchestrators use trails to:

- exchange scenarios between tools, teams and vendors without lock-in;
- treat agent behavior as a versioned, reviewable artifact;
- enforce safety mechanically: approvals before side effects, loop guards.

## 2. Relationship to the other standards and to MCP / Agent Skills

TarelGo publishes its bundle standards in wave 1 — three data-bundle
formats, each recognized by its format tag:

| Standard | Format tag | Covers |
|---|---|---|
| TRAIL (this document) | `tarelgo-trail/1.0` | scenario graphs |
| CONNECT ([CONNECT.md](CONNECT.md)) | `tarelgo-connect/1.0` | provider-agnostic outbound service connections |
| PROFILE ([PROFILE.md](PROFILE.md)) | `tarelgo-profile/1.0` | compatibility profiles: region, locale, policy |

TRAIL, CONNECT and PROFILE do NOT compete with MCP or with Agent Skills; they
cover ground those standards do not:

- **MCP** standardizes tool transport — how an orchestrator talks to tool
  servers. A TRAIL `action` node MAY target a connect whose provider type is
  `mcp`, so trails can drive MCP tools, but TRAIL itself defines no transport.
- **Agent Skills** (and the TarelGo Skill Pack, format tag
  `tarelgo-skill/1.0`, standardized in wave 2 as TGS-4) package instructions
  and knowledge for an agent. A trail contains no instructions; it wires
  operations into an executable graph. The two compose: a skill says how the
  agent should behave, a trail fixes what actually runs.

## 3. Format

Every trail is a single JSON object. Its first field is the format tag:
`"format": "tarelgo-trail/1.0"`. The format tag makes a TarelGo bundle
recognizable by people, tools and importers — before any parsing logic runs,
a reader knows whose standard the file speaks and which wire contract applies.

### 3.1 Minimal example

```json
{
  "format": "tarelgo-trail/1.0",
  "meta": {
    "name": "release-notify",
    "version": "1.0.0",
    "roles": ["AIA"],
    "permissions": { "network": true, "secrets": false, "fs": false, "approvals": false }
  },
  "start": "fetch",
  "nodes": [
    { "id": "fetch", "type": "action", "params": { "op": "http_request", "method": "GET", "url": "https://api.example.com/v1/status" } },
    { "id": "done", "type": "end", "params": { "result": "ok" } }
  ],
  "edges": [ { "from": "fetch", "to": "done", "when": "then" } ]
}
```

### 3.2 Top-level fields

| Field | Type | Required | Description |
|---|---|---|---|
| `format` | string | yes | MUST be exactly `tarelgo-trail/1.0` (schema `const`). |
| `meta` | object | yes | Scenario metadata, see 3.3. |
| `start` | string | yes | Id of the start node; MUST match exactly one node id. |
| `nodes` | array | yes | 1–256 nodes, see 3.4. |
| `edges` | array | yes | 0–1024 edges, see 3.5; MAY be empty only for a single-node trail. |

### 3.3 `meta` object

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | yes | Lowercase-hyphen name, `^[a-z][a-z0-9-]{1,31}$`. |
| `version` | string | yes | Semver, `^[0-9]+\.[0-9]+\.[0-9]+$`. |
| `description` | string | no | 1–500 characters. |
| `roles` | array | yes | 1–3 unique items from `AIKI` (planner), `AIA` (executor), `NEURO` (learner). |
| `permissions` | object | yes | Four required booleans: `network`, `secrets`, `fs`, `approvals`. |

### 3.4 Node object

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | `^[a-z0-9_]{1,16}$`; unique within the trail. |
| `type` | string | yes | One of `action`, `condition`, `hitl`, `transform`, `end`. |
| `params` | object | yes | Type-specific parameters, see section 4. |
| `side_effect` | boolean | no | Default `false`. `true` means the node changes external state. |

### 3.5 Edge object

| Field | Type | Required | Description |
|---|---|---|---|
| `from` | string | yes | Source node id. |
| `to` | string | yes | Target node id. |
| `when` | string | yes | One of `then`, `else`, `xor`, `default` (semantics below). |

Edge semantics:

| `when` | Meaning |
|---|---|
| `then` | Normal or positive continuation. |
| `else` | Negative branch of a `condition`; fail-safe path of a `hitl`. |
| `xor` | Exclusive alternative: among all `xor` edges leaving one node, exactly one is taken. |
| `default` | Fallback continuation, e.g. the error path of an `action`. |

`condition` and `hitl` nodes branch via `then`/`else`; `action` and
`transform` nodes continue via `then` with an optional `default` error path;
an `end` node SHOULD have no outgoing edges.

## 4. Node types

### 4.1 `action` — invoke an operation of a service

Two mutually exclusive forms.

Form 1 — invoke an operation of a Connect-defined service:

| Field | Type | Required | Description |
|---|---|---|---|
| `connect` | string | yes | Id of a CONNECT bundle ([CONNECT.md](CONNECT.md)). |
| `op` | string | yes | Capability-style operation name, e.g. `places.search`. |
| `label` | string | no | 1–120 characters. |

Form 2 — direct HTTP request:

| Field | Type | Required | Description |
|---|---|---|---|
| `op` | string | yes | MUST be `http_request`. |
| `method` | string | yes | One of `GET`, `POST`, `PUT`, `DELETE`. |
| `url` | string | yes | Absolute URI, up to 2048 characters. |
| `label` | string | no | 1–120 characters. |

The `op` name of form 1 MUST be a capability registered in the kernel
capability registry (see [README.md](README.md)).

### 4.2 `condition` — branch on data

| Field | Type | Required | Description |
|---|---|---|---|
| `left` | string | yes | Left operand: a data path or literal, 1–200 characters. |
| `op` | string | yes | One of `==`, `!=`, `contains`, `regex`, `gt`, `lt`. |
| `right` | string | yes | Right operand, up to 200 characters. |

### 4.3 `hitl` — human-in-the-loop approval

| Field | Type | Required | Description |
|---|---|---|---|
| `channel` | string | yes | One of `telegram`, `discord`, `email`, `panel`. |
| `timeout_sec` | integer | yes | 30–86400 seconds. |
| `fail_safe` | string | yes | MUST be `reject`: on timeout or delivery failure the request is rejected. |

### 4.4 `transform` — reshape data

| Field | Type | Required | Description |
|---|---|---|---|
| `engine` | string | yes | `jsonpath` or `jinja`. |
| `expr` | string | yes | 1–1000 characters. |

Expressions are evaluated over data only, never code — no `eval`, no code
execution. `jsonpath` selects from the context document; `jinja` renders text
from it.

### 4.5 `end` — terminal node

| Field | Type | Required | Description |
|---|---|---|---|
| `result` | string | yes | `ok` or `fail`. |

## 5. Validation rules

The key words MUST, SHOULD and MAY are to be interpreted as described in
RFC 2119. The JSON Schema enforces the structural parts of the contract: the
format tag, enums, patterns, required fields and size bounds. The graph rules
below are semantic — what the schema cannot check; an importing orchestrator
MUST run them and refuse a trail that fails any of them.

- **R1 — approval before side effects.** If an `action` node has
  `side_effect: true`, a `hitl` node MUST precede it on every path from
  `start`.
- **R2 — loop protection.** No cycle may exist in the graph without a
  `condition` node on it.
- **R3 — permissions cover node needs.** `meta.permissions` MUST cover what
  the nodes do:

  | Node need | Required permission |
  |---|---|
  | `action` with `connect` or `http_request` | `network` |
  | `hitl` node | `approvals` |
  | `transform` that produces or reads files | `fs` |
  | transforms operating on data only | none |

  `secrets` MUST be `true` only when the trail itself resolves secret values;
  connects handle their own credentials at the connection layer.

- **R4 — versioning.** `meta.version` MUST be semver. The `format` tag and
  `meta.version` are versioned independently: the format tag is wire
  compatibility, `meta.version` is the scenario revision.
- **R5 — graph integrity.** Every node id MUST be unique; every edge endpoint
  MUST exist; every node MUST be reachable from `start` (orphans are invalid).

### 5.1 What the schema cannot check

R1, R2 and R5 are graph properties; the cross-file parts of R3 (whether a
`connect` id and `op` name really exist) are registry lookups. The schema
sees none of these. The reference implementation performs them in its kernel
tree validator at import time.

## 6. Versioning

- The format tag `tarelgo-trail/1.0` is the wire contract. It changes only
  for breaking changes; any 1.x orchestrator MUST be able to import any 1.x
  trail.
- `meta.version` is the scenario revision, following semver: patch for
  wording or parameter fixes, minor for additive nodes or edges, major for
  behavioral change.

## 7. Reference implementation: TarelGo AIA v0.9.x

The reference implementation of TRAIL is the kernel of
[TarelGo AIA v0.9.x](https://github.com/TarelGo/tarelgo-aia). The kernel's
action-tree engine executes trails through its `THEN`, `AND`, `OR`, `XOR`,
`IF`, `ELSE`, `NOT`, `NOR` and `NAND` operators; the kernel tree validator
performs the semantic checks of section 5 when a trail is imported; `hitl`
nodes map to the kernel's `wait_approval` over the Telegram, Discord, email
and panel channels with fail-safe reject; the `roles` field names the kernel
breeds `AIKI` (planner), `AIA` (executor) and `NEURO` (learner).

## 8. License

This specification is published under the MIT license; see
[LICENSE](LICENSE).
