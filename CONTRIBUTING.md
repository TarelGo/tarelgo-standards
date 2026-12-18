# Contributing to TarelGo Standards

Thank you for helping make the agentic web speak a common language.

## Ground rules

- **English only** in specs, schemas, tools and commit messages.
- Normative keywords follow RFC 2119: MUST, MUST NOT, SHOULD, SHOULD NOT,
  MAY — always in caps.
- **Standards describe shipped code** (see [GOVERNANCE.md](GOVERNANCE.md)):
  a normative change without a reference-implementation proof will not merge.
- **Data, not code:** distribution formats defined here never carry
  executables, and conformance examples never include them.

## What a good pull request contains

1. The edited `standards/TGS-N-*.md` — with a changelog-style note in its
   header block (spec version, date).
2. Updated `schemas/*.json`, if the format changed structurally.
3. Updated `examples/`, `test-vectors/` and `registry/formats.yaml` when the
   change touches anything machine-checkable.
4. For `.tskill` examples: rebuild them with `tools/tskill_sign.py` so the
   committed artifacts still verify against `tools/tskill_verify.py`.

## Local checks before you open a PR

```bash
pip install -r tools/requirements.txt

# schemas are valid JSON Schema draft 2020-12 and examples validate
python -c "import json,glob;from jsonschema import Draft202012Validator as V; \
  [V.check_schema(json.load(open(f))) for f in glob.glob('schemas/*.schema.json')]; print('schemas ok')"

# the signed example artifact verifies against the published test vector
python tools/tskill_verify.py examples/skill-pack/hello-tarelgo-v1.0.0.tskill \
    --pin tarelgo-examples="$(cat test-vectors/skill-pack/public-key.b64)"
```

## Commit style

`TGS-<N>: <what changed>` — for example:

```
TGS-4: document artifact.json manifest_sha256 as REQUIRED
TGS-5: add caps block to the discovery document
registry: add tarelgo-trail/1.1 draft entry
```

## Reporting a security problem with a standard

Do not open a public issue for protocol vulnerabilities that expose deployed
instances. Follow the disclosure policy of the reference implementation:
<https://github.com/TarelGo/tarelgo-aia/blob/main/SECURITY.md>.
