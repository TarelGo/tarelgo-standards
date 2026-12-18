#!/usr/bin/env bash
#
# TarelGo Standards - example validator.
#
# Validates every examples/*.json file against the JSON Schema in schemas/
# that matches its file-name prefix (trail-*.json -> trail.schema.json, and so
# on), checks that each file's "format" tag matches that schema, and runs a
# few light semantic checks. Prints one line per file and exits non-zero on
# any failure.

set -euo pipefail

cd "$(dirname "$0")"

if ! python3 -c "import jsonschema" >/dev/null 2>&1; then
    echo "ERROR: the python3 package 'jsonschema' is required but not installed."
    echo "Install it with:  pip install jsonschema"
    echo "or, without root: pip install --user jsonschema"
    exit 1
fi

python3 - <<'PY'
import json
import re
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:
    print("ERROR: a jsonschema version with Draft 2020-12 support is required (jsonschema >= 4.0).")
    print("Install it with:  pip install -U jsonschema")
    sys.exit(1)

ROOT = Path.cwd()
SCHEMA_DIR = ROOT / "schemas"
EXAMPLE_DIR = ROOT / "examples"

# File-name prefix -> (schema file, expected format tag).
MAP = {
    "trail": ("trail.schema.json", "tarelgo-trail/1.0"),
    "connect": ("connect.schema.json", "tarelgo-connect/1.0"),
    "profile": ("profile.schema.json", "tarelgo-profile/1.0"),
}

ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,31}$")


def semantic_checks(prefix, data):
    """Light checks that the JSON Schemas cannot express."""
    out = []
    if prefix == "trail":
        ids = [n.get("id") for n in data.get("nodes", []) if isinstance(n, dict)]
        if len(ids) != len(set(ids)):
            out.append("duplicate node ids")
        known = set(ids)
        if data.get("start") not in known:
            out.append("start node {!r} does not exist".format(data.get("start")))
        for edge in data.get("edges", []):
            if isinstance(edge, dict):
                for side in ("from", "to"):
                    if edge.get(side) not in known:
                        out.append("edge references unknown node {!r}".format(edge.get(side)))
    elif prefix == "connect":
        for entry in data.get("fallback", []):
            if isinstance(entry, dict) and entry.get("id") == data.get("id"):
                out.append("fallback entry references the connect itself (self-reference)")
    elif prefix == "profile":
        for key in ("connects", "adapters"):
            for ref in data.get(key, []):
                if not ID_RE.match(str(ref)):
                    out.append("{} id {!r} is not lowercase-hyphen".format(key, ref))
    return out


validators = {}
for schema_file, _ in sorted(MAP.values()):
    if schema_file in validators:
        continue
    schema = json.loads((SCHEMA_DIR / schema_file).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)  # the schema itself must be valid
    validators[schema_file] = Draft202012Validator(schema)

files = sorted(EXAMPLE_DIR.glob("*.json"))
if not files:
    print("ERROR: no *.json files found in examples/")
    sys.exit(1)

failed = 0
for path in files:
    problems = []
    prefix = path.name.split("-", 1)[0]
    if prefix not in MAP:
        problems.append("file name must start with 'trail-', 'connect-' or 'profile-'")
    else:
        schema_file, expected_format = MAP[prefix]
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append("not valid JSON: {}".format(exc))
            data = None
        if data is not None and not isinstance(data, dict):
            problems.append("top level of a TarelGo bundle must be a JSON object")
            data = None
        if isinstance(data, dict):
            got = data.get("format")
            if got != expected_format:
                problems.append("format tag is {!r}, expected {!r}".format(got, expected_format))
            for err in sorted(validators[schema_file].iter_errors(data), key=lambda e: str(e.path)):
                where = "/".join(str(p) for p in err.path) or "(root)"
                problems.append("schema {}: {}".format(where, err.message))
            problems.extend(semantic_checks(prefix, data))

    if problems:
        failed += 1
        print("FAIL {}".format(path.name))
        for problem in problems:
            print("     - {}".format(problem))
    else:
        print("OK {}".format(path.name))

print("{}/{} example files valid".format(len(files) - failed, len(files)))
sys.exit(1 if failed else 0)
PY
