# Code of Conduct

> **Trails are data. Skills are signed. Doors are scoped. Webhooks are gated.**

TarelGo Standards is a specification-first project. We want proposals, reviews, and disagreements to stay **technical, honest, and safe for everyone** — regardless of background, language, employer, or experience level.

Part of the **TarelGo** ecosystem — [tarelgo.com](https://tarelgo.com)

---

## Scope

This Code applies to all project spaces:

- GitHub repository: issues, pull requests, discussions, reviews, commit messages;
- Community spaces linked from the project;
- Specification drafts, schemas, examples, test vectors, and registry entries;
- Any space where you represent TarelGo Standards or the TarelGo ecosystem.

It also applies when an implementation claims conformance to these standards: you are responsible for respecting the target services' terms, rate limits, and local laws.

---

## Expected behavior

1. **Critique proposals, not people.**  
   Disagree with the wire format, the scope, or the compatibility story — never with the author.

2. **Cite RFC 2119.**  
   "It works for me" is not a review. Use **MUST**, **SHOULD**, **MAY** and point to the specific clause.

3. **Keep secrets secret.**  
   Never post real tokens, private keys, `.env` contents, or private logs in issues, PRs, or screenshots. Scrub before pasting.

4. **Conformance over convenience.**  
   "My implementation doesn't do that" is not a reason to weaken a normative requirement — it is a reason to file an errata or a new version.

5. **Data-only means data-only.**  
   Do not propose formats that embed executables, scripts, or opaque binary payloads.

6. **Respect external implementations.**  
   Do not test vulnerabilities against other people's live instances. Report privately via [SECURITY.md](SECURITY.md).

7. **Honest about state.**  
   Do not present draft or review-stage standards as accepted or frozen.

---

## Unacceptable behavior

- Harassment, hate speech, threats, personal attacks, doxxing.
- Discriminatory or sexualized language or imagery in project spaces.
- Publishing private data, credentials, tokens, or security details publicly.
- Deliberately breaking validators, schemas, registry files, test vectors, or CI.
- Encouraging or demonstrating bypass of signature gates, HMAC checks, OAuth scopes, quotas, or PKCE requirements.
- Misrepresenting the status of a standard (draft → review → accepted → frozen → deprecated).
- Using the project name or ecosystem to impersonate maintainers or mislead implementers.
- Any conduct that would reasonably be considered inappropriate in a professional technical community.

---

## Reporting & enforcement

- **Security vulnerabilities or leaked secrets** — do **not** open a public issue. Follow [SECURITY.md](SECURITY.md).
- **Other Code of Conduct issues** — contact the maintainers privately via the contacts at [tarelgo.com](https://tarelgo.com) or through GitHub maintainers' private contact.

Enforcement is pragmatic and proportional:

1. Clarification or private warning.
2. Edit or removal of offending content.
3. Temporary restriction from project spaces.
4. Permanent ban for severe or repeated violations.

Maintainers handle reports confidentially and in good faith. Retaliation against reporters is itself a violation.

---

## Attribution

Inspired by the spirit of the Contributor Covenant v2.1, adapted for the TarelGo specification process: thin specs, thick conformance, data-only bundles, fail-closed gates.

License: MIT — see [LICENSE](LICENSE).

**Powered by TarelGo** — [tarelgo.com](https://tarelgo.com)