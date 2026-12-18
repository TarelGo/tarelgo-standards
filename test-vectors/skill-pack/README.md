# TGS-4 test vector — signed artifact, published example key

This directory is a **reproducible test vector** for TGS-4
(`tarelgo-skill/1.0` + `tarelgo-artifact/1.0`). Everything here was produced
with the deterministic signer `tools/tskill_sign.py` from the example bundle
`examples/skill-pack/hello-tarelgo/`.

| File | What it is |
|------|------------|
| `seed.hex` | The 32-byte Ed25519 seed this keypair was derived from: `sha256("tarelgo-standards TGS-4 example keypair seed v1 (TEST ONLY - never use in production)")`, 64 lowercase hex chars. |
| `public-key.b64` | The matching public key: raw 32 bytes, standard base64 — this is the value a host pins for publisher `tarelgo-examples`. |
| `manifest.json` | The exact canonical manifest bytes inside the artifact (the byte sequence the signature covers). |
| `manifest.sig` | The detached Ed25519 signature over `manifest.json`, standard base64. |
| `artifact.json` | The unsigned informational envelope of the artifact. |

**The key is PUBLISHED ON PURPOSE — it is a test vector, not a secret.**
Never sign real skills with it: anyone can reproduce the private half from
the seed above.

## Reproduce and verify

```bash
# 1. verify the committed artifact against the published key
pip install -r tools/requirements.txt
python tools/tskill_verify.py examples/skill-pack/hello-tarelgo-v1.0.0.tskill \
    --pin "tarelgo-examples=$(cat test-vectors/skill-pack/public-key.b64)"
#    -> verdict=verified

# 2. rebuild the artifact byte-identically (deterministic ZIP + canonical manifest)
python tools/tskill_sign.py examples/skill-pack/hello-tarelgo \
    --seed-hex "$(cat test-vectors/skill-pack/seed.hex)" \
    --out /tmp/rebuilt.tskill
python - <<'PY'
import hashlib, pathlib
a = hashlib.sha256(pathlib.Path("examples/skill-pack/hello-tarelgo-v1.0.0.tskill").read_bytes()).hexdigest()
b = hashlib.sha256(pathlib.Path("/tmp/rebuilt.tskill").read_bytes()).hexdigest()
print("byte-identical rebuild:", a == b)
PY

# 3. cross-check against the reference implementation kernel
#    (TarelGo AIA): skills.inspect_skill_artifact(data) reports
#    format="tarelgo-skill/1.0", signed=True
```

Note: `artifact.json` embeds an `exported_at` timestamp, so a rebuilt
artifact is byte-identical only within the same second — the canonical
manifest itself (and therefore the signature) is always byte-identical.
