# Security Policy

> **Trails are data. Skills are signed. Doors are scoped. Webhooks are gated.**

TarelGo Standards defines signed artifacts (**TGS-4**), OAuth 2.1 + PKCE agent doors (**TGS-5**), and token-gated ingest webhooks (**TGS-6**). We take vulnerabilities in these specifications, their JSON Schemas, and the reference tooling seriously.

Part of the **TarelGo** ecosystem — [tarelgo.com](https://tarelgo.com)

---

## Reporting a vulnerability

**Do not open a public GitHub issue.**

Use GitHub's private vulnerability reporting on this repository (**Security → Report a vulnerability**), or contact the maintainers via [tarelgo.com](https://tarelgo.com).

Please include:

1. **Affected standard / file** — e.g. `TGS-4`, `schemas/skill-manifest.schema.json`, `tools/tskill_verify.py`, `validate.py`, `registry/formats.yaml`.
2. **Impact** — what an attacker can do: bypass signature verification, forge an artifact, widen OAuth scope, replay an ingest webhook, bypass HMAC check, escape data-only constraint, etc.
3. **Reproduction** — minimal JSON, command, schema path, or test vector. **Scrub all secrets, tokens, and private keys.**
4. **Affected version(s)** — spec version (`1.0.0` / `1.1.0`) and/or commit SHA.
5. **Suggested fix** (optional).

We aim to:

- **Acknowledge** within 72 hours;
- **Triage** within 7 days;
- **Publish an advisory** (GitHub Security Advisory) once a fix or mitigation exists, crediting the reporter unless anonymity is requested.

---

## Scope

**In scope:**

- Normative requirements and spec texts: `TRAIL.md`, `CONNECT.md`, `PROFILE.md`, `standards/TGS-4..6`.
- JSON Schemas in `schemas/` (Draft 2020-12).
- Reference tooling in `tools/` (`tskill_sign.py`, `tskill_verify.py`).
- Validators: `validate.sh`, `validate.py`.
- Test vectors in `test-vectors/`.
- Registry and capability strings in `registry/formats.yaml`.

**Out of scope:**

- Vulnerabilities in **implementations** of these standards — including the TarelGo AIA kernel, its plugins, and third-party orchestrators. Report those to the respective maintainers; for TarelGo AIA see [tarelgo-aia/SECURITY.md](https://github.com/TarelGo/tarelgo-aia/blob/main/SECURITY.md).
- Vulnerabilities in third-party services merely referenced in examples.
- Issues requiring physical access to a user's device or a compromised local machine.

---

## Safe harbor

We will not pursue legal action against researchers who:

- Report privately and allow reasonable time to fix before disclosure;
- Do not access, modify, or exfiltrate other people's data;
- Do not publicly disclose details before a coordinated fix is available.

---

## Security invariants of the standards

These properties are normative and MUST hold for conforming implementations:

- **Data-only distribution** — no executables, embedded scripts, or opaque binary blobs in any bundle.
- **Secrets never travel** — `CONNECT` carries secret *names* only; `.tskill` artifacts carry *public* keys only.
- **Signature gate** — TGS-4 artifacts MUST be verified with Ed25519 against a pinned publisher key before install; unverified artifacts go to quarantine, never to execution.
- **PKCE S256 only** — TGS-5 Agent Door refuses `plain`; one scope per door; per-client daily caps enforced.
- **HMAC ingest** — TGS-6 webhook doors verify payload signatures and enforce body + daily caps.
- **Opaque errors** — errors carry correlation refs, never internal stack traces or secret echoes.

The reference implementation ([TarelGo AIA](https://github.com/TarelGo/tarelgo-aia)) enforces all of the above in fail-closed mode.

---

## Supported versions

| Collection version | Status | Notes |
|---|---|---|
| `1.1.x` (wave 2) | Supported | TGS-1..6 |
| `1.0.x` (wave 1) | Supported | TGS-1..3, security fixes backported |
| `< 1.0.0` | Unsupported | Drafts only |

Format tags (`tarelgo-*/1.0`) are frozen once shipped; breaking changes land as `/2.0`.

---

License: MIT — see [LICENSE](LICENSE).  
**Powered by TarelGo** — [tarelgo.com](https://tarelgo.com)