# TGS-4: TarelGo Skill Pack

| | |
|---|---|
| **Standard** | TGS-4 |
| **Title** | TarelGo Skill Pack |
| **Format tags** | `tarelgo-skill/1.0` (bundle) · `tarelgo-artifact/1.0` (distribution artifact) | **Wave** | 2 — trust & doors |
| **Spec version** | 1.0.0 |
| **State** | Active |
| **Date** | 2026-12-18 |
| **Authors** | TarelGo Development |
| **License** | MIT |
| **Reference implementation** | [TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) ≥ 0.9.99 — `aia/skills.py` |
| **Schemas** | [`skill-front-matter.schema.json`](../schemas/skill-front-matter.schema.json) · [`skill-manifest.schema.json`](../schemas/skill-manifest.schema.json) · [`artifact-envelope.schema.json`](../schemas/artifact-envelope.schema.json) |
| **Tools** | [`tools/tskill_sign.py`](../tools/tskill_sign.py) · [`tools/tskill_verify.py`](../tools/tskill_verify.py) |

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be
interpreted as described in RFC 2119.

## 1. Abstract

TGS-4 defines a portable, cryptographically verifiable format for **AI agent
skills**: bundles of instructions and reference data that an agent READS and
then acts on through the host's normal, guarded action surface. A skill is
**data, never code** — there is no execution semantics in this format, and a
conforming host MUST refuse any file that is not plain data.

The standard has three layers:

1. **Bundle** (`tarelgo-skill/1.0`) — a directory with a `SKILL.md`
   (YAML front-matter + markdown body) and optional data resources.
2. **Manifest** — a canonical JSON document (front-matter + a SHA-256 digest
   of every file) that is the exact byte sequence covered by the signature.
3. **Artifact** (`tarelgo-artifact/1.0`, file suffix `.tskill`) — a single
   deterministic ZIP file that travels: the bundle files, the manifest, the
   detached signature and an informational envelope.

Trust is established per host through a **publisher key trust store**: a
signature that verifies against a pinned publisher key promotes a skill to
`verified`; anything else lands in `quarantined` and is invisible to agents
until a human administrator reviews it. Label trust is never trusted: the
`publisher` field is a display label — the KEY is the identity.

## 2. Terminology

| Term | Meaning |
|------|---------|
| **Host** (kernel) | The runtime that verifies, stores, serves and quotas skills. |
| **Bundle** | A directory of files forming one skill (`tarelgo-skill/1.0`). |
| **`SKILL.md`** | The required entry file: YAML front-matter + markdown body. |
| **Manifest** | Canonical JSON (§6) — front-matter plus per-file SHA-256 digests. |
| **Artifact** | The distribution ZIP (`.tskill`, `tarelgo-artifact/1.0`). |
| **Publisher** | The entity that signs a manifest; identified by an Ed25519 public key, displayed by a free-text label. |
| **Trust store** | Host-local list of pinned `(publisher, public key)` pairs. |
| **Quarantine** | The status in which a skill is stored but NOT served to agents, pending human review. |
| **Review** | A human administrator's explicit accept action (`reviewed`). |

## 3. Model and security posture

    skills are data -> the host never executes a skill -> a hostile skill
    can only try to talk an agent into something, and every dangerous move
    still hits the host's own guards (human-in-the-loop approvals, action
    policies, quotas).

Consequences that are normative:

- The bundle format MUST NOT gain executable content, templates that expand
  into code, or "run me" primitives. If a future version needs them, that is
  a new format tag, not a 1.x addition.
- A host SHOULD render/serve skill content as inert data (no HTML
  interpretation, no template expansion) wherever humans or agents read it.

## 4. Bundle

A bundle is a directory tree whose files are:

- `SKILL.md` — REQUIRED, UTF-8, YAML front-matter (§5) + markdown body;
- any number of resource files with suffixes `.md`, `.txt`, `.json`,
  `.yaml`, `.csv` — all OPTIONAL.

Limits a conforming host MUST enforce:

| Limit | Value |
|-------|-------|
| `SKILL.md` size | ≤ 64 KiB |
| Any single resource file | ≤ 256 KiB |
| Whole bundle total | ≤ 1 MiB |
| File count (including `SKILL.md`) | ≤ 32 |

Path rules: relative POSIX paths, no leading `/`, no `.` or `..` segments.
A file with any other suffix — in particular anything executable or
binary — MUST be rejected at install/import time.

The markdown body MUST NOT be empty: a skill must instruct something.

## 5. `SKILL.md` front-matter

The front-matter is a YAML mapping between two `---` delimiter lines. A
conforming host MUST reject unknown keys and bad values (strict parsing —
a skill must say exactly what it is). After normalization the parsed object
MUST validate against [`skill-front-matter.schema.json`](../schemas/skill-front-matter.schema.json).

| Key | Req | Rules |
|-----|-----|-------|
| `format` | MUST | Exactly `tarelgo-skill/1.0`. A missing or foreign tag is a hard rejection — the tag is what makes a TarelGo bundle recognizable by people and tools. |
| `api` | MUST | `">=major.minor"` (the only supported constraint form). Installs only when its (major, minor) ≤ the host's Skills API version. |
| `name` | MUST | `^[a-z][a-z0-9-]{1,31}$` — lowercase, digits, hyphens, 2–32 chars, unique per host instance. |
| `version` | MUST | Semver, three numeric parts (`^[0-9]+\.[0-9]+\.[0-9]+$`). |
| `publisher` | MUST | 1–64 chars; hosts normalize to lowercase. Display label only — trust comes from the key. |
| `description` | MAY | Human text; hosts clip to 300 chars. |
| `caps` | MAY | Mapping with optional `network` and `actions` lists — what the skill will ASK agents to do. Display-only in 1.0: it feeds the admin review surface and grants nothing. |
| `limits` | MAY | Mapping with optional `runs_per_day` (integer 0–10000). Kernel-enforced per UTC day; 0 = unlimited unless the host applies a stricter default. |

Example (the shipped reference bundle
[`examples/skill-pack/hello-tarelgo/SKILL.md`](../examples/skill-pack/hello-tarelgo/SKILL.md)):

```yaml
---
format: tarelgo-skill/1.0
api: ">=1.0"
name: hello-tarelgo
version: 1.0.0
publisher: tarelgo-examples
description: The smallest possible TarelGo skill — greets the operator and points at the open standards.
caps:
  network: []
  actions: []
limits:
  runs_per_day: 100
---
```

## 6. Canonical manifest

The manifest is the object that the signature covers. It MUST be serialized
exactly like this (the "canonical form"):

- JSON object with four top-level keys: `format`, `api`, `skill`, `files`;
- UTF-8 bytes of `JSON.stringify`-equivalent output with **sorted keys**,
  **no insignificant whitespace** (separators `,` and `:`), and **non-ASCII
  characters kept literally** (never `\u`-escaped);
- `format` — the constant `tarelgo-skill/1.0`, baked into every signed
  manifest so the signature itself vouches for the standard;
- `api` — the Skills API version the exporting host provides (e.g. `"1.0"`);
- `skill` — the normalized front-matter object of §5 (without its
  `format` key; the top-level `format` field carries the tag);
- `files` — mapping `relative POSIX path -> lowercase hex SHA-256` of the
  exact file bytes, `SKILL.md` included, covering every bundle file.

The reference serialization in Python:

```python
json.dumps(payload, sort_keys=True, ensure_ascii=False,
           separators=(",", ":")).encode("utf-8")
```

The exact bytes of this document are what gets signed. Receivers MUST
re-serialize from the parsed object (or verify the raw bytes hash) rather
than trusting any pretty-printed copy.

## 7. Signatures and trust

### 7.1 Keys and signatures

- Algorithm: **Ed25519** (RFC 8032), PureEdDSA over the exact manifest bytes
  — no pre-hash.
- Publisher public key: raw 32 bytes, **standard base64** (44 chars ending
  `=`).
- Signature: the 64-byte Ed25519 signature, **standard base64**, carried as
  the text content of the artifact's `manifest.sig` entry.

### 7.2 Publisher identity and trust store

- The `publisher` front-matter value is a display label. It MUST NOT be
  treated as identity.
- Identity is the Ed25519 public key. A host SHOULD maintain a trust store
  of pinned `(publisher label, public key)` pairs, managed by a human
  administrator only.
- Custody of the host's own publisher key is host-specific; the reference
  implementation Fernet-encrypts the private half at rest, exactly like
  every other secret on the host.

### 7.3 Status pipeline (normative)

| Situation | Status |
|-----------|--------|
| Signature verifies against a key pinned for that publisher | `verified` — served to agents (subject to `limits`, `disabled`, review state) |
| Signature valid against the envelope key, publisher NOT pinned | `quarantined` — stored, NOT served; a human MUST review before use |
| Signature does not verify | **refused outright** — nothing is written to disk |
| Human administrator accepts a quarantined skill | `reviewed` — served like `verified` |

Hosts MUST default to fail-closed: silence never approves, an absent pin
never promotes, and a tampered artifact never lands.

## 8. Distribution artifact (`.tskill`, `tarelgo-artifact/1.0`)

The artifact is a single ZIP file that carries a bundle from one host to
another with a verifiable custody chain.

### 8.1 Contents

| Entry | Content |
|-------|---------|
| `SKILL.md` | The bundle entry file (first entry). |
| resource files | Every remaining bundle file, sorted, relative POSIX paths as entry names. |
| `manifest.json` | The canonical manifest bytes (§6). |
| `manifest.sig` | Base64 signature text (§7.1) over `manifest.json`. |
| `artifact.json` | The unsigned informational envelope (§8.2). |

Entries MUST be written deterministically — fixed timestamp (1980-01-01
00:00:00), fixed mode (0644), DEFLATE — so the same content produces the
same artifact bytes. The artifact file size MUST NOT exceed 2 MiB.

Transport SHOULD use the media type `application/vnd.tarelgo.tskill`; the
reference implementation currently sends `application/zip` with a
`Content-Disposition` attachment. Receivers MUST NOT rely on the media
type: the artifact self-identifies by content.

### 8.2 Envelope (`artifact.json`)

Unsigned, informational, extensible (unknown fields MUST be ignored). It
MUST validate against [`artifact-envelope.schema.json`](../schemas/artifact-envelope.schema.json)
and MUST contain:

| Field | Meaning |
|-------|---------|
| `artifact_format` | Constant `tarelgo-artifact/1.0`. |
| `skill_format` | Constant `tarelgo-skill/1.0`. |
| `skill_pack` | Skills API version of the exporter (e.g. `"1.0"`). |
| `exported_by` | Product/version string, e.g. `tarelgo-aia/0.9.99`. |
| `exported_at` | RFC 3339 UTC timestamp. |
| `publisher` | Equals `manifest.skill.publisher` (cross-checked). |
| `publisher_key_b64` | The Ed25519 public key the signature must verify against. |
| `manifest_sha256` | SHA-256 of the exact `manifest.json` bytes (cross-checked). |

### 8.3 Import algorithm (normative)

A conforming host MUST run, in order, and MUST stop at the first failure:

1. Size gate: artifact ≤ 2 MiB; ZIP opens.
2. Entry set: `manifest.json`, `manifest.sig`, `artifact.json` present; the
   remaining entries equal exactly the manifest's `files` keys.
3. Manifest gate: `format == tarelgo-skill/1.0`; `skill` and `files` are
   mappings; `skill.name/version/publisher` present.
4. Data-only gate: every file suffix ∈ allowed set (§4).
5. Caps: per-file ≤ 256 KiB; bundle total ≤ 1 MiB.
6. Integrity: every file's SHA-256 equals the manifest digest — a mismatch
   is a tampered artifact and MUST be refused.
7. Envelope cross-check: `manifest_sha256` (when present) equals the
   SHA-256 of the manifest bytes; `publisher` (when present) equals
   `manifest.skill.publisher`.
8. Signature gate: `manifest.sig` verifies against `publisher_key_b64` —
   otherwise refuse outright (nothing written).
9. Consistency gate: re-parsing `SKILL.md` MUST produce exactly the
   manifest's `skill` object; the body MUST NOT be empty.
10. Trust pipeline (§7.3): pinned publisher → `verified`, otherwise →
    `quarantined` for human review.
11. Install: write the bundle, store the record with the ORIGINAL signature
    and key (custody chain preserved), audit the event.

Name conflict policy: a conforming host MUST refuse to overwrite an
installed skill; replacement is an explicit remove-then-import.

### 8.4 Export preconditions (normative)

Before a host exports an installed skill as an artifact it MUST verify:

- every pinned file exists on disk and still hashes to the registry digest
  (no drift);
- the bundle contains NO unlisted files (a planted file refuses the export);
- the rebuilt manifest hashes to the registry's manifest fingerprint —
  the artifact therefore carries exactly the signature that was verified at
  install time.

A drifted skill MUST refuse to export (loudly) — re-import or review it
first.

## 9. Lifecycle

```
author bundle -> sign -> .tskill
    -> import (or folder install)  -> integrity + signature gates
        -> verified (pinned key)          -> served
        -> quarantined (unknown key)      -> human review -> reviewed -> served
    -> serve (quota'd by limits.runs_per_day) -> integrity check on read
    -> export (drift-refusing)        -> .tskill travels to another host
    -> disable / remove               -> audit trail everywhere
```

Hosts SHOULD re-verify bundle integrity against the registry digests when
serving (auto-quarantine on drift), so a skill whose files changed under it
stops being served until a human looks at it.

## 10. Conformance

A conforming **host** MUST: enforce §4–§6 limits and strict parsing; bake
`format` into the manifest; implement §7.3 fail-closed statuses; implement
the full §8.3 import algorithm; refuse executables everywhere. It SHOULD:
maintain the trust store, re-verify on serve, support out-of-band review
tooling. It MAY: extend the envelope with additional informational fields.

A conforming **tool** (signer/verifier) MUST: produce or consume the exact
canonical manifest (§6); produce deterministic artifacts (§8.1); refuse
spec-violating input. It MAY offer key management beyond the seed/PEM forms.

## 11. Security considerations

- **Prompt injection is the residual threat.** A signed skill can still
  contain text that tries to talk an agent into harmful actions. Signing
  proves authorship, not safety — that is what the human review gate and
  the host's action guards are for. Publishers SHOULD keep `caps` accurate;
  reviewers SHOULD read the whole body.
- **Tamper evidence, not tamper resistance.** Anyone can re-sign a manifest
  with their own key. Verification is meaningful only relative to a pinned
  key; the `publisher` label alone proves nothing.
- **The envelope is unsigned.** `artifact.json` may be edited without
  breaking the signature; the cross-checks in §8.3 keep it honest. Trust
  decisions MUST be based on the manifest signature, never on envelope text.
- **Key custody.** Publish keys over a channel that resists substitution
  (HTTPS, the pinned copy in this repo's `test-vectors/` is for TESTING
  only). Rotating a publisher key means a new pin and a re-review of the
  publisher's skills.
- **Resource exhaustion** is bounded by the §4 caps and the artifact size
  gate.

## 12. Reference implementation

[TarelGo AIA](https://github.com/TarelGo/tarelgo-aia) — `aia/skills.py`
implements every MUST of this standard, tested by `tests/test_local_v099.py`
(install → verify → tamper-reject → export → import cycle, 48 checks green).
The shipped bundle `skills/tarelgo-aia-remote/` is a real
`tarelgo-skill/1.0` bundle. The artifact exchange is exposed over TGS-5
doors: `GET /api/v1/skills/{name}/artifact` (export) and
`POST /api/v1/skills/import` (import, scope `skills:install`) — the TGS-5 doors.

## 13. IANA considerations

This document registers no IANA actions. The vendor media type
`application/vnd.tarelgo.tskill` and the format tags live in
[`registry/formats.yaml`](../registry/formats.yaml).

## 14. References

- RFC 2119, RFC 8174 — requirement keywords.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (Ed25519).
- RFC 6234 — US Secure Hash Algorithms (SHA-256).
- [Keep a Changelog / SemVer](https://semver.org/) — version field syntax.
- TGS-5 — the door an external agent uses to export/import artifacts.
- TGS-6 — the door platform webhooks use to push events into a host.
