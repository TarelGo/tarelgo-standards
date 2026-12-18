# TGS-5: TarelGo Agent Door

| | |
|---|---|
| **Standard** | TGS-5 |
| **Title** | TarelGo Agent Door — how an external AI agent operates a host orchestrator |
| **Format tag** | `tarelgo-agent-door/1.0` |
| **Wave** | 2 — trust & doors |
| **Spec version** | 1.0.0 |
| **State** | Active |
| **Date** | 2026-12-18 |
| **Authors** | TarelGo Development |
| **License** | MIT |
| **Reference implementation** | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) ≥ 0.9.99 — `aia/oauth.py`, `aia/web/routes_api.py`, `aia/web/routes_oauth.py` |
| **Schemas** | [`agent-door-discovery.schema.json`](../schemas/agent-door-discovery.schema.json) |
| **Examples** | [`examples/agent-door/discovery.json`](../examples/agent-door/discovery.json) · [`examples/agent-door/flow.http`](../examples/agent-door/flow.http) |

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be
interpreted as described in RFC 2119.

## 1. Abstract

TGS-5 defines how an **external AI agent** — another orchestrator, a
chatbot, an IDE assistant, a cron worker — authenticates to and operates a
**host** (an orchestrator such as TarelGo AIA) without ever holding a human
session: OAuth 2.1 authorization-code flow with PKCE, a fixed
one-scope-per-door catalogue, per-client daily caps, opaque errors, and a
brand header so every caller always knows whose kernel answered.

The defining property of the TarelGo model is **the human is the leader**:

> An external agent can NEVER self-authorize. Every grant starts with a
> human administrator clicking Approve inside the host's admin surface.

## 2. Terminology

| Term | Meaning |
|------|---------|
| **Host** | The orchestrator exposing the doors. |
| **Agent (client)** | The external AI agent connecting to the host. |
| **Door** | One HTTPS endpoint behind one scope. |
| **Consent** | The human administrator's approve/deny decision that starts every grant. |
| **Client cap** | Per-client daily limits (tokens issued, API calls). |
| **Handshake** | The identity door an agent calls first (`/me`). |

## 3. Discovery

A conforming host SHOULD serve, unauthenticated, at
`GET /.well-known/tarelgo-door.json` a discovery document that MUST
validate against [`agent-door-discovery.schema.json`](../schemas/agent-door-discovery.schema.json).

Required fields: `format` (constant `tarelgo-agent-door/1.0`), `server`
(product name), `version` (product version). Typical optional fields when
the door stands: `api_base`, `token_endpoint`, `revocation_endpoint`,
`authorization` (`"admin-consent"` or `"public-authorize"`),
`oob_code_uri`, `scopes` (name → description), `skill_pack`,
`skills_format`, `artifact_format`, `caps`.

When the OAuth surface is standing down (a kill switch), the host SHOULD
still serve the document with `"oauth_enabled": false` and WITHOUT the
endpoint fields — an agent learns the door exists but is closed. Clients
MUST ignore unknown fields (the document is extensible).

## 4. Authentication

### 4.1 Profile

- **OAuth 2.1 authorization-code flow with PKCE.** `code_challenge_method`
  MUST be `S256`; `plain` is refused. Public clients only — a conforming
  host does not issue client secrets to agents (agents keep secrets worse
  than humans do).
- Grant types on the token endpoint: `authorization_code` and
  `refresh_token` only. Anything else → `unsupported_grant_type`.
- Tokens are **opaque bearer tokens** (RFC 6750). A conforming host MUST
  store only a hash of them (the reference implementation stores SHA-256).
- **Refresh rotation with reuse detection:** every refresh rotates the
  refresh token; presenting an already-rotated one MUST revoke the whole
  token family (stolen-token detection).
- **Revocation:** RFC 7009 endpoint; HTTP 200 even when the token was
  already invalid. Disabling or deleting a client MUST kill its token
  family.
- Authorization endpoint: form/GET with `client_id`, `redirect_uri`,
  `scope`, `state`, `code_challenge`, `code_challenge_method`. Redirect
  URIs are pre-registered by the admin (1–8 URIs; `https://`, loopback
  `http://127.0.0.1` / `http://localhost`, and the out-of-band URI
  `urn:ietf:wg:oauth:2.0:oob`).

### 4.2 Consent is human

In the `admin-consent` model (the TarelGo model, and what the reference
implementation ships):

- the authorization endpoint lives INSIDE the host's admin surface,
  protected by the same session machinery as every other admin page;
- an external agent cannot reach it, cannot self-authorize, and cannot
  escalate a partial grant;
- the human sees exactly which scopes the client asks for and approves or
  denies; the decision is audited;
- the resulting code flows back either by redirect or — for agents without
  a reachable redirect endpoint — out-of-band: the admin copies the code
  into the agent's configuration.

A host MAY implement `public-authorize` instead; then it owns the usual
OAuth 2.1 obligations for a public authorize endpoint.

### 4.3 Token endpoint contract

`POST {token_endpoint}` with `application/x-www-form-urlencoded`:

| Field | `authorization_code` | `refresh_token` |
|-------|----------------------|-----------------|
| `grant_type` | `authorization_code` | `refresh_token` |
| `code` | the consented code | — |
| `redirect_uri` | the exact registered URI used | — |
| `code_verifier` | PKCE verifier | — |
| `client_id` | required | required |
| `refresh_token` | — | current refresh token |

Success — `200` with JSON:

```json
{
  "access_token": "…",
  "token_type": "Bearer",
  "expires_in": 900,
  "refresh_token": "…",
  "scope": "tasks:submit skills:read"
}
```

Failure — `400` with RFC 6749 JSON: `{"error": "invalid_grant",
"error_description": "…"}`. Descriptions MUST be public-safe: never quote
internals, file names or stored hashes (CWE-209/CWE-497).

### 4.4 Caps (normative defaults of the reference implementation)

| Cap | Default | Environment knob |
|-----|---------|------------------|
| Access token TTL | 15 min | `TARELGO_OAUTH_ACCESS_TTL_MIN` |
| Refresh token TTL | 14 days | `TARELGO_OAUTH_REFRESH_TTL_DAYS` |
| Tokens per client per UTC day | 20 | `TARELGO_OAUTH_TOKENS_PER_DAY` |
| API calls per client per UTC day | 300 | `TARELGO_OAUTH_API_CALLS_PER_DAY` |

Exceeding a token cap → the token endpoint refuses; exceeding the API-call
cap → every door answers `429`. A conforming host MUST enforce a daily
API-call cap per client (Unbounded Consumption is the classic agent failure
mode); the concrete defaults are implementation choices.

## 5. Scopes — one scope, one door

Scopes form a fixed catalogue. Each scope maps to exactly ONE door; no
scope → no door. The client cannot request what it was not registered
with; the consent page shows the registered subset. The reference
catalogue:

| Scope | Door | Effect |
|-------|------|--------|
| `tasks:submit` | `POST {api_base}/tasks` | Create a real kernel task through the same guards a local plugin would pass. |
| `tasks:read` | `GET {api_base}/tasks/{id}/runs` | Read runs of one task. |
| `approvals:read` | `GET {api_base}/approvals` | List pending human-in-the-loop approvals. |
| `approvals:resolve` | `POST {api_base}/approvals/{id}/verdict` | Apply a human verdict (a HITL transport: the agent may carry the decision, a human made it). |
| `skills:read` | `GET {api_base}/skills` · `GET {api_base}/skills/{name}/artifact` | List installed skill packs, read reviewed bodies, download signed artifacts. |
| `skills:install` | `POST {api_base}/skills/import` | Import a `tarelgo-artifact/1.0` file — lands `quarantined` unless its publisher key is already pinned (TGS-4 §7.3). |
| `events:read` | `GET {api_base}/events` | Read the last entries of the host event log. |

Hosts MAY extend the catalogue with vendor-prefixed scopes (`vendor:*`).
The catalogue lives in [`registry/formats.yaml`](../registry/formats.yaml).

**Trust boundary (normative):** an external agent can distribute skills but
can never grant them trust. Importing with `skills:install` follows the
TGS-4 pipeline unchanged — unknown publishers land quarantined for a human
review, and no API call can pin a key.

## 6. Doors — HTTP surface rules

Every door under `api_base`:

- authenticates with `Authorization: Bearer <access token>` (RFC 6750);
- a missing/invalid/expired token → `401` with
  `WWW-Authenticate: Bearer realm="TarelGo-AIA"` and a JSON body
  `{"ok": false, "error": "<public-safe code>"}`;
- a valid token without the door's scope → `403` with the scope named;
- an IP allowlist MAY apply on top (same knob as the host's admin surface);
- every call MUST be audited with the acting client visible
  (`oauth:<client_id>` in the reference implementation);
- errors MUST be opaque JSON — `{"ok": false, "error": "<code>"}` — never
  exception text, stack traces, paths or internal host names.

The **handshake door** `POST {api_base}/me` (scope `events:read` in the
reference catalogue) answers `POST` — not GET, so a naive crawler that
never reads a token still gets nothing worth reading — with:

```json
{
  "ok": true,
  "client": "my-agent",
  "client_id": "cli_0f1e2d3c4b5a6987",
  "scopes": ["events:read", "skills:read"],
  "api": "tarelgo-aia 0.9.99",
  "skill_pack": "1.0",
  "skills_format": "tarelgo-skill/1.0",
  "artifact_format": "tarelgo-artifact/1.0"
}
```

An agent SHOULD call the handshake first and pace itself against the
published caps instead of hammering the doors into 429s.

## 7. Brand identity

- Every door response (and every public webhook/health response) SHOULD
  carry `X-TarelGo-AIA: <product>/<version>` — in the reference
  implementation `tarelgo-aia/0.9.99` — so a caller always sees whose
  kernel answered, even through proxies.
- Outbound HTTP calls made by host components SHOULD identify with
  `User-Agent: TarelGo-AIA/<version>`.
- The 401 realm string is `TarelGo-AIA` (RFC 6750).

## 8. Conformance

A conforming **host** MUST: implement §4.1 (OAuth 2.1 + PKCE S256, rotation
with family revocation, RFC 7009), enforce per-client daily caps, keep the
one-scope-one-door catalogue auditable, answer `401` with the branded
realm, keep errors opaque, and never let an agent self-authorize in the
`admin-consent` model. It SHOULD: publish the discovery document, the
handshake door, and per-client caps in discovery. It MAY: extend scopes,
run an IP allowlist, implement `public-authorize`.

A conforming **agent** MUST: use PKCE S256, store no client secret, honor
429s and token TTLs, and treat skill bodies as untrusted data (TGS-4 §11).
It SHOULD: read discovery before calling anything, prefer the handshake
door first.

## 9. Security considerations

- **The consent click is the root of trust.** Every mitigation in this
  standard assumes the human decision happened. UI spoofing of the consent
  page, CSRF on the consent POST and session fixation are host-critical
  vulnerabilities — the reference implementation binds the consent flow to
  the admin session and CSRF machinery.
- **Opaque errors everywhere.** Error text is an attack surface
  (CWE-209/497); descriptions quote at most the refused request's own
  fields.
- **Refresh reuse detection** converts a stolen refresh token into a
  revoked family — agents MUST expect occasional family revocation when
  they run concurrently from two machines with one refresh token.
- **Caps are a brake, not a wall.** A compromised client can still spend
  its daily budget; the caps exist so the blast radius is a day, not an
  hour.
- **Out-of-band code delivery** is phishing-sensitive: the admin copies
  the code to the agent through a channel the admin already trusts.

## 10. Reference implementation

[TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) ≥ 0.9.99:
`aia/oauth.py` (clients, codes, tokens, rotation, caps), `aia/web/routes_oauth.py`
(consent + public token/revoke endpoints), `aia/web/routes_api.py` (the
`/api/v1` doors), `/.well-known/tarelgo-door.json` (discovery). The shipped
skill bundle `skills/tarelgo-aia-remote/` teaches an external agent how to
operate an instance over these doors — it is itself a TGS-4 bundle, which
is the ecosystem working as designed.

## 11. IANA considerations

No IANA actions. The `.well-known` suffix `tarelgo-door.json` and the scope
catalogue are tracked in [`registry/formats.yaml`](../registry/formats.yaml).

## 12. References

- OAuth 2.1 (draft-ietf-oauth-v2-1), RFC 6749, RFC 6750, RFC 7009, RFC 7636 (PKCE).
- RFC 2119 / RFC 8174 — requirement keywords.
- TGS-4 — the skill format the `skills:*` doors exchange.
- TGS-6 — the inbound door for platform webhooks.
