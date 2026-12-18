## What & why

- **TGS ID(s):**
- **Kind:** spec / schema / example / test-vector / tool / registry / docs
- **Related issue:** Closes #

## Normative impact

- [ ] New normative requirement(s) — RFC 2119 keywords used (**MUST** / **SHOULD** / **MAY**)
- [ ] Errata / clarification only
- [ ] Breaking change — new major version (`tarelgo-*/2.0`)
- [ ] No normative change

## Scope & invariants

- [ ] No overlap with TGS-1..6 — or composition documented
- [ ] Data-only: no executables, no embedded scripts
- [ ] No secrets, tokens, or private keys
- [ ] Format tag registered in `registry/formats.yaml`

## Validation

- [ ] `./validate.sh` passes
- [ ] `python3 validate.py` passes
- [ ] `tools/tskill_verify.py` returns `verdict=verified` (if TGS-4 touched)
- [ ] Docs updated (`README.md`, `GOVERNANCE.md`, `CHANGELOG.md`)
- [ ] Not a private security report — those follow [SECURITY.md](SECURITY.md)