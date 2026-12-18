#!/usr/bin/env python3
"""validate.py — full conformance harness for this repository (both waves).

Wave 1 (TGS-1..3): delegates to validate.sh (every examples/*.json bundle
against its schema + light semantic checks).
Wave 2 (TGS-4..6): JSON Schema validity of every schema file, example and
vector documents, the signed .tskill artifact (signature chain via
tools/tskill_verify.py), rebuild determinism, the format registry and every
spec cross-link.

Requires: python3 with jsonschema (wave 2 also uses pyyaml).
Exits non-zero on any failure.
"""
import glob
import pathlib
import re
import subprocess
import sys

import yaml
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent
fails = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name)


# 1. every schema is valid draft 2020-12
schemas = {}
for path in sorted(glob.glob(str(ROOT / "schemas" / "*.schema.json"))):
    doc = __import__("json").loads(pathlib.Path(path).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(doc)
    schemas[pathlib.Path(path).name] = doc
check(f"schemas valid draft-2020-12 ({len(schemas)} files)", len(schemas) == 8)

# 2. wave-1 examples (schema + format tag + semantic checks)
r = subprocess.run(["bash", "validate.sh"], cwd=ROOT, capture_output=True, text=True)
check("validate.sh (wave-1 examples) green", r.returncode == 0,
      (r.stdout.strip().splitlines() or [""])[-1])

# 3. wave-2 documents
manifest = __import__("json").loads((ROOT / "test-vectors/skill-pack/manifest.json").read_text(encoding="utf-8"))
Draft202012Validator(schemas["skill-manifest.schema.json"]).validate(manifest)

envelope = __import__("json").loads((ROOT / "test-vectors/skill-pack/artifact.json").read_text(encoding="utf-8"))
Draft202012Validator(schemas["artifact-envelope.schema.json"]).validate(envelope)

md_text = (ROOT / "examples/skill-pack/hello-tarelgo/SKILL.md").read_text(encoding="utf-8")
fm = re.match(r"\A---\s*\n(.*?)\n---", md_text, re.DOTALL).group(1)
Draft202012Validator(schemas["skill-front-matter.schema.json"]).validate(yaml.safe_load(fm))

discovery = __import__("json").loads((ROOT / "examples/agent-door/discovery.json").read_text(encoding="utf-8"))
Draft202012Validator(schemas["agent-door-discovery.schema.json"]).validate(discovery)

responses = __import__("json").loads((ROOT / "examples/ingest/responses.json").read_text(encoding="utf-8"))
n_bodies = sum(1 for k, v in responses.items() if not k.startswith("_"))
for k, v in responses.items():
    if not k.startswith("_"):
        Draft202012Validator(schemas["ingest-door.schema.json"]).validate(v)
check("wave-2 example/vector documents validate (manifest, envelope, front-matter, discovery, "
      f"{n_bodies} ingest responses)", n_bodies == 7)

# 4. signed artifact verifies against the published test key
pin = (ROOT / "test-vectors/skill-pack/public-key.b64").read_text().strip()
r = subprocess.run([sys.executable, "tools/tskill_verify.py",
                    "examples/skill-pack/hello-tarelgo-v1.0.0.tskill",
                    "--pin", "tarelgo-examples=" + pin],
                   cwd=ROOT, capture_output=True, text=True)
check("tskill_verify.py verdict=verified", "verdict=verified" in r.stdout, r.stdout.strip())

# 5. rebuild determinism (canonical manifest + detached signature)
subprocess.run([sys.executable, "tools/tskill_sign.py", "examples/skill-pack/hello-tarelgo",
                "--seed-hex", (ROOT / "test-vectors/skill-pack/seed.hex").read_text().strip(),
                "--out", "/tmp/rebuilt.tskill"], cwd=ROOT, capture_output=True, text=True)
import zipfile
def core(p):
    zf = zipfile.ZipFile(p)
    return zf.read("manifest.json"), zf.read("manifest.sig")
a = core(ROOT / "examples/skill-pack/hello-tarelgo-v1.0.0.tskill")
b = core("/tmp/rebuilt.tskill")
check("rebuild determinism (manifest.json + manifest.sig byte-identical)", a == b)

# 6. registry completeness
reg = yaml.safe_load((ROOT / "registry/formats.yaml").read_text(encoding="utf-8"))
tags = [f["tag"] for f in reg["formats"]]
check("registry lists all seven format tags",
      tags == ["tarelgo-trail/1.0", "tarelgo-connect/1.0", "tarelgo-profile/1.0",
               "tarelgo-skill/1.0", "tarelgo-artifact/1.0",
               "tarelgo-agent-door/1.0", "tarelgo-ingest/1.0"])

# 7. spec cross-links resolve
link_re = re.compile(r"\]\(([^)#\s]+\.(?:md|json|sh|txt|yaml))\)")
dead = []
for spec in list((ROOT / "standards").glob("*.md")) + [ROOT / n for n in
        ("README.md", "TRAIL.md", "CONNECT.md", "PROFILE.md",
         "GOVERNANCE.md", "CONTRIBUTING.md", "CHANGELOG.md")]:
    for m in link_re.finditer(spec.read_text(encoding="utf-8")):
        target = m.group(1)
        if not target.startswith("http") and not (spec.parent / target).resolve().exists():
            dead.append(f"{spec.name} -> {target}")
check("spec relative links resolve", not dead, str(dead))

print()
print("TARELGO STANDARDS: " + ("ALL GREEN" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(0 if not fails else 1)
