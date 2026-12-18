#!/usr/bin/env python3
"""TGS-4 signer — build a signed tarelgo-artifact/1.0 (.tskill) from a bundle.

Takes a bundle directory (SKILL.md + optional resource files), builds the
canonical manifest of the TarelGo Skill Pack standard (TGS-4,
tarelgo-skill/1.0), signs it with a detached Ed25519 signature and packs
everything into one .tskill ZIP artifact.

Usage:
    python tskill_sign.py <bundle_dir> --seed-hex <64 hex chars> --out <file>.tskill
    python tskill_sign.py <bundle_dir> --key-pem <publisher.pem> --out <file>.tskill

--seed-hex derives the key deterministically (for test vectors and CI);
--key-pem loads a real publisher key (PKCS#8 PEM, like the reference
implementation stores internally). Exactly one is required.

The signer mirrors the reference implementation (tarelgo-aia,
aia/skills.py): same front-matter normalization, same canonical JSON, same
deterministic ZIP entries (fixed 1980 timestamp, mode 0644, DEFLATE), so
artifacts produced here import into any conforming host unchanged.

Deps: pip install -r requirements.txt   (pyyaml, cryptography)
"""
import argparse
import base64
import hashlib
import io
import json
import pathlib
import re
import sys
import time
import zipfile

import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

FORMAT_TAG = "tarelgo-skill/1.0"
ARTIFACT_FORMAT = "tarelgo-artifact/1.0"
SKILLS_API_VERSION = "1.0"

NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,31}$")
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
API_RE = re.compile(r"^>=(\d+)\.(\d+)$")
ALLOWED_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".csv"}

BODY_LIMIT = 64 * 1024       # SKILL.md cap
FILE_LIMIT = 256 * 1024      # any single resource file cap
TOTAL_LIMIT = 1024 * 1024    # whole bundle cap
FILES_LIMIT = 32             # max files in a bundle (SKILL.md included)
ARTIFACT_MAX_BYTES = 2 * TOTAL_LIMIT


class SpecError(ValueError):
    """A TGS-4 conformance error found in the input."""


def parse_skill_md(text: str) -> tuple[dict, str]:
    """SKILL.md -> (normalized front-matter dict, body). Mirrors the
    reference implementation: unknown keys and bad values are REJECTED,
    publisher lowercased, description clipped, limits normalized."""
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, re.DOTALL)
    if not m:
        raise SpecError("SKILL.md must start with a YAML front-matter block (--- ... ---)")
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError as exc:
        raise SpecError(f"invalid front-matter YAML: {str(exc)[:200]}") from exc
    if not isinstance(meta, dict):
        raise SpecError("front-matter must be a YAML mapping")

    allowed = {"api", "format", "name", "version", "publisher", "description", "caps", "limits"}
    unknown = set(meta) - allowed
    if unknown:
        raise SpecError(f"unknown front-matter keys: {sorted(unknown)}")

    fmt = str(meta.get("format") or "")
    if fmt != FORMAT_TAG:
        raise SpecError(f'front-matter must declare "format: {FORMAT_TAG}" (got {fmt!r})')

    name = str(meta.get("name") or "")
    if not NAME_RE.match(name):
        raise SpecError(f"bad skill name {name!r}: lowercase letters, digits, hyphens, 2-32 chars")
    version = str(meta.get("version") or "")
    if not VERSION_RE.match(version):
        raise SpecError(f"bad version {version!r}: use semver like 1.0.0")
    api = str(meta.get("api") or "")
    if not API_RE.match(api):
        raise SpecError('api must look like ">=1.0"')
    publisher = str(meta.get("publisher") or "").strip().lower()
    if not publisher or len(publisher) > 64:
        raise SpecError("publisher is required (1-64 chars)")
    description = str(meta.get("description") or "").strip()[:300]

    caps = meta.get("caps") or {}
    if not isinstance(caps, dict):
        raise SpecError("caps must be a mapping")
    if set(caps) - {"network", "actions"}:
        raise SpecError("caps may only contain network/actions lists")
    limits = meta.get("limits") or {}
    if not isinstance(limits, dict) or set(limits) - {"runs_per_day"}:
        raise SpecError("limits may only contain runs_per_day")
    try:
        runs_per_day = max(0, min(10000, int(limits.get("runs_per_day") or 0)))
    except (TypeError, ValueError):
        raise SpecError("limits.runs_per_day must be an integer")
    meta = {"api": api, "name": name, "version": version, "publisher": publisher,
            "description": description, "caps": caps, "limits": {"runs_per_day": runs_per_day}}
    return meta, (m.group(2) or "")


def collect_bundle(bundle: pathlib.Path) -> dict[str, bytes]:
    """Read every bundle file (relative POSIX path -> bytes) with the TGS-4
    limits enforced: data-only suffixes, per-file and total caps, file count."""
    if not bundle.is_dir():
        raise SpecError(f"bundle directory not found: {bundle}")
    if not (bundle / "SKILL.md").is_file():
        raise SpecError("bundle is missing SKILL.md")
    files: dict[str, bytes] = {}
    total = 0
    for path in sorted(bundle.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle).as_posix()
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            raise SpecError(f"file '{rel}' is not allowed in a TarelGo skill "
                            f"bundle — data only, never executables")
        raw = path.read_bytes()
        if rel == "SKILL.md" and len(raw) > BODY_LIMIT:
            raise SpecError(f"SKILL.md exceeds {BODY_LIMIT} bytes")
        if len(raw) > FILE_LIMIT:
            raise SpecError(f"file '{rel}' exceeds {FILE_LIMIT} bytes")
        total += len(raw)
        if total > TOTAL_LIMIT:
            raise SpecError(f"bundle exceeds {TOTAL_LIMIT} bytes")
        files[rel] = raw
    if len(files) > FILES_LIMIT:
        raise SpecError(f"bundle exceeds {FILES_LIMIT} files")
    return files


def manifest_bytes(meta: dict, files: dict[str, str]) -> bytes:
    """Canonical manifest: the exact bytes the signature covers. Fixed
    serialization: UTF-8, sorted keys, separators ',' ':', non-ASCII kept."""
    payload = {"format": FORMAT_TAG, "api": SKILLS_API_VERSION,
               "skill": meta, "files": files}
    return json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def zf_entry(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    """One deterministic ZIP entry (fixed timestamp, mode 0644): the same
    content always produces the same artifact bytes."""
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def load_key(args) -> tuple[Ed25519PrivateKey, str]:
    """Return (private key, publisher public key b64) from --seed-hex or --key-pem."""
    if bool(args.seed_hex) == bool(args.key_pem):
        raise SpecError("pass exactly one of --seed-hex / --key-pem")
    if args.seed_hex:
        seed = bytes.fromhex(args.seed_hex)
        if len(seed) != 32:
            raise SpecError("--seed-hex must be exactly 64 hex chars (32 bytes)")
        key = Ed25519PrivateKey.from_private_bytes(seed)
    else:
        key = serialization.load_pem_private_key(
            pathlib.Path(args.key_pem).read_bytes(), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise SpecError("--key-pem is not an Ed25519 private key")
    pub = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return key, base64.b64encode(pub).decode()


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a signed TGS-4 .tskill artifact")
    ap.add_argument("bundle", help="bundle directory (SKILL.md + resources)")
    ap.add_argument("--out", required=True, help="output .tskill path")
    ap.add_argument("--seed-hex", help="deterministic 32-byte seed, 64 hex chars (test vectors)")
    ap.add_argument("--key-pem", help="publisher private key, PKCS#8 PEM (real signing)")
    args = ap.parse_args()

    try:
        bundle = pathlib.Path(args.bundle)
        skill_md = (bundle / "SKILL.md").read_bytes()
        meta, body = parse_skill_md(skill_md.decode("utf-8"))
        if not body.strip():
            raise SpecError("SKILL.md body is empty — a skill must instruct something")
        files = collect_bundle(bundle)
        files_sha = {rel: hashlib.sha256(raw).hexdigest() for rel, raw in files.items()}
        manifest = manifest_bytes(meta, files_sha)
        key, publisher_key_b64 = load_key(args)
        signature_b64 = base64.b64encode(key.sign(manifest)).decode()
        envelope = json.dumps({
            "artifact_format": ARTIFACT_FORMAT,
            "skill_format": FORMAT_TAG,
            "skill_pack": SKILLS_API_VERSION,
            "exported_by": "tskill_sign.py/1.0",
            "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "publisher": meta["publisher"],
            "publisher_key_b64": publisher_key_b64,
            "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        }, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8")

        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel in ["SKILL.md"] + sorted(r for r in files if r != "SKILL.md"):
                zf_entry(zf, rel, files[rel])
            zf_entry(zf, "manifest.json", manifest)
            zf_entry(zf, "manifest.sig", signature_b64.encode("utf-8"))
            zf_entry(zf, "artifact.json", envelope)
        print(f"signed {meta['name']} v{meta['version']} (publisher {meta['publisher']!r})")
        print(f"manifest sha256 {hashlib.sha256(manifest).hexdigest()}")
        print(f"publisher key b64 {publisher_key_b64}")
        print(f"artifact {out} ({out.stat().st_size} bytes)")
        return 0
    except (SpecError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
