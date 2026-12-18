# PROFILE — Compatibility Profiles

Version 1.0.0 — 2026-12-18 — Status: stable
Standard ID: TGS-3 (wave 1 — data bundles)
Bundle format tag: `tarelgo-profile/1.0` — Schema: [`schemas/profile.schema.json`](schemas/profile.schema.json)

## 1. Purpose

PROFILE is a provider-agnostic JSON format that pins the environment an
orchestrator runs in: which region preset applies, which locale, timezone and
currency to assume, which connects and adapters are active, and how fallbacks
may be used. One set of trails can run unchanged across regions: the trail
says what to do, the profile says with which services, adapters and rules.

Orchestrators use profiles to:

- select the active set of connects and adapters per region or deployment;
- localize defaults (locale, timezone, currency) for generated content;
- fix one explicit fallback policy instead of per-call judgment.

## 2. Relationship to the other standards and to MCP / Agent Skills

TarelGo publishes its bundle standards in wave 1 — three data-bundle
formats, each recognized by its format tag:

| Standard | Format tag | Covers |
|---|---|---|
| TRAIL ([TRAIL.md](TRAIL.md)) | `tarelgo-trail/1.0` | scenario graphs |
| CONNECT ([CONNECT.md](CONNECT.md)) | `tarelgo-connect/1.0` | provider-agnostic outbound service connections |
| PROFILE (this document) | `tarelgo-profile/1.0` | compatibility profiles: region, locale, policy |

PROFILE does NOT compete with MCP or with Agent Skills; it covers ground
those standards do not:

- **MCP** standardizes tool transport; a profile is not a transport and
  defines no protocol behavior.
- **Agent Skills** (and the TarelGo Skill Pack, format tag
  `tarelgo-skill/1.0`, standardized in wave 2 as TGS-4) package instructions
  and knowledge; a profile carries no instructions.
- Within the TarelGo triad: PROFILE sits on top — it selects which CONNECTs
  are active and which fallback policy applies while TRAILs run.

## 3. Format

Every profile is a single JSON object. Its first field is the format tag:
`"format": "tarelgo-profile/1.0"`. The format tag makes a TarelGo bundle
recognizable by people, tools and importers — before any parsing logic runs,
a reader knows whose standard the file speaks and which wire contract applies.

### 3.1 Minimal example

```json
{
  "format": "tarelgo-profile/1.0",
  "profile": "ru",
  "locale": "ru-RU",
  "timezone": "Europe/Moscow",
  "currency": "RUB",
  "connects": ["yandex-maps", "openstreetmap"],
  "adapters": ["telegram-link", "max-adapter"],
  "fallback_policy": "chain",
  "version": "1.0.0"
}
```

### 3.2 Top-level fields

| Field | Type | Required | Description |
|---|---|---|---|
| `format` | string | yes | MUST be exactly `tarelgo-profile/1.0` (schema `const`). |
| `profile` | string | yes | One of `global`, `ru`, `cn`, `custom`. |
| `locale` | string | yes | `^[a-z]{2}(-[A-Z]{2})?$`, e.g. `en-US`, `ru-RU`, `zh-CN`. |
| `timezone` | string | yes | IANA timezone name, e.g. `UTC`, `Europe/Moscow`, `Asia/Shanghai`. |
| `currency` | string | yes | ISO 4217 code, `^[A-Z]{3}$`. |
| `connects` | array | yes | Ids of active CONNECT bundles. |
| `adapters` | array | yes | Ids of active adapter plugins (messenger and email bridges). |
| `fallback_policy` | string | yes | One of `strict`, `degrade`, `chain`, see 3.3. |
| `version` | string | yes | Semver of this declaration. |
| `notes` | string | no | 1–500 characters. |

### 3.3 Fallback policies

| Policy | Meaning |
|---|---|
| `strict` | Fallback use is forbidden; a failed call fails the step. |
| `degrade` | Falling back to a declared fallback is allowed; every degradation is logged with a warning. |
| `chain` | The declared fallback chain of every listed connect is the authoritative route. |

## 4. Validation rules

The key words MUST, SHOULD and MAY are to be interpreted as described in
RFC 2119. The JSON Schema enforces the structural parts of the contract: the
format tag, enums, patterns and required fields. The rules below are
normative.

- **R1 — custom inherits global.** A profile with `profile: custom` inherits
  `global` and overrides only what it declares.
- **R2 — registry existence.** Every id in `connects` and `adapters` MUST
  exist in the orchestrator's registry at load time.
- **R3 — chain completeness.** `fallback_policy: chain` requires every listed
  connect to declare a `fallback`; the terminal entry of a chain declares
  `fallback: []`.
- **R4 — strict means strict.** `fallback_policy: strict` forbids fallback
  use, even when connects declare one.
- **R5 — degrade warns.** `fallback_policy: degrade` allows falling back;
  every degradation MUST be logged with a warning.

### 4.1 What the schema cannot check

R2 is a registry lookup; R1, R3, R4 and R5 are policy semantics that span
multiple files (a profile plus the connects it activates). The schema sees
none of these. The orchestrator MUST evaluate them at load time.

## 5. Versioning

- The format tag `tarelgo-profile/1.0` is the wire contract. It changes only
  for breaking changes; any 1.x orchestrator MUST be able to import any 1.x
  profile.
- `version` is the revision of this declaration, following semver.

## 6. Reference implementation: TarelGo AIA v0.9.x

The reference implementation is the kernel of
[TarelGo AIA v0.9.x](https://github.com/TarelGo/tarelgo-aia). Profiles map to
the kernel's region presets, which select the active connects and adapters
for a deployment. Adapter ids name kernel adapter plugins such as
`telegram-link`, `max-adapter` and `wechat-adapter`; the `fallback_policy`
maps onto the kernel's quota and fallback behavior around its Connects.

## 7. License

This specification is published under the MIT license; see
[LICENSE](LICENSE).
