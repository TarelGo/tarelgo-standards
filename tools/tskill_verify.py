#!/usr/bin/env python3
"""TGS-4 verifier — validate a .tskill artifact against the standard.

Runs the full conformance algorithm of TGS-4 (tarelgo-skill/1.0 +
tarelgo-artifact/1.0) exactly as a conforming host must, with no state and
no disk writes:

  1. structural checks  — ZIP opens, every required entry present, no
     unexpected entries, manifest speaks tarelgo-skill/1.0, envelope speaks
     tarelgo-artifact/1.0, manifest file list equals the artifact contents;
  2. integrity checks   — every suffix allowed, per-file and total caps,
     every file hash equals the signed manifest, envelope manifest_sha256
     and publisher cross-checked against the manifest;
  3. signature checks   — the detached Ed25519 signature in manifest.sig is
     verified against the publisher key carried in artifact.json, and (when
     provided via --pin) against the receiver's pinned publisher keys.

Exit codes: 0 = valid and signature verified; 2 = structurally valid but the
signature does not verify (tampered or unknown key) — a conforming host
refuses to trust it; 1 = invalid artifact / usage error.

Usage:
    python tskill_verify.py <file>.tskill [--pin publisher=key_b64 ...] [--json]

Deps: pip install -r requirements.txt   (cryptography only; yaml is needed
only for --meta validation which is not required here)
"""
import argparse
import base64
import hashlib
import io
import json
import pathlib
import sys
import zipfile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

FORMAT_TAG = "tarelgo-skill/1.0"
ARTIFACT_FORMAT = "tarelgo-artifact/1.0"
EXTRA_ENTRIES = {"manifest.json", "manifest.sig", "artifact.json"}
ALLOWED_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".csv"}
FILE_LIMIT = 256 * 1024
TOTAL_LIMIT = 1024 * 1024
ARTIFACT_MAX_BYTES = 2 * TOTAL_LIMIT


def verify_sig(manifest_bytes: bytes, sig_b64: str, key_b64: str) -> bool:
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(key_b64))
        pub.verify(base64.b64decode(sig_b64), manifest_bytes)
        return True
    except (InvalidSignature, ValueError):
        return False


def verify(artifact: pathlib.Path, pins: dict[str, str]) -> dict:
    """Full TGS-4 conformance pass. Returns a report dict; raises SpecError
    (subclass of ValueError) on any structural/integrity failure."""
    data = artifact.read_bytes()
    if len(data) > ARTIFACT_MAX_BYTES:
        raise ValueError(f"artifact exceeds {ARTIFACT_MAX_BYTES} bytes")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("not a ZIP artifact") from exc
    with zf:
        names = set(zf.namelist())
        missing = EXTRA_ENTRIES - names
        if missing:
            raise ValueError(f"missing artifact entries {sorted(missing)} — "
                             f"this is not a {ARTIFACT_FORMAT} file")
        manifest_bytes = zf.read("manifest.json")
        try:
            manifest = json.loads(manifest_bytes.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("manifest.json is not valid JSON") from exc
        if not isinstance(manifest, dict) or manifest.get("format") != FORMAT_TAG:
            raise ValueError(f"the manifest does not speak {FORMAT_TAG}")
        sig_b64 = zf.read("manifest.sig").decode("utf-8").strip()
        envelope = json.loads(zf.read("artifact.json").decode("utf-8"))
        if not isinstance(envelope, dict) or envelope.get("artifact_format") != ARTIFACT_FORMAT:
            raise ValueError(f"the envelope must declare artifact_format {ARTIFACT_FORMAT}")
        meta = manifest.get("skill")
        files_in = manifest.get("files")
        if not isinstance(meta, dict) or not isinstance(files_in, dict):
            raise ValueError("manifest must carry 'skill' and 'files' mappings")
        for key in ("name", "version", "publisher"):
            if not str(meta.get(key) or ""):
                raise ValueError(f"manifest skill entry is missing '{key}'")
        if names - EXTRA_ENTRIES != set(files_in):
            raise ValueError("manifest file list does not match the artifact contents")
        payload: dict[str, bytes] = {}
        total = 0
        for rel in sorted(files_in):
            if pathlib.Path(rel).suffix.lower() not in ALLOWED_SUFFIXES:
                raise ValueError(f"file '{rel}' is not allowed — data only, never executables")
            raw = zf.read(rel)
            total += len(raw)
            if len(raw) > FILE_LIMIT:
                raise ValueError(f"file '{rel}' exceeds {FILE_LIMIT} bytes")
            if total > TOTAL_LIMIT:
                raise ValueError(f"artifact bundle exceeds {TOTAL_LIMIT} bytes")
            if hashlib.sha256(raw).hexdigest() != files_in[rel]:
                raise ValueError(f"file '{rel}' does not match the signed manifest — tampered")
            payload[rel] = raw
        want = str(envelope.get("manifest_sha256") or "")
        if want and want != hashlib.sha256(manifest_bytes).hexdigest():
            raise ValueError("envelope manifest_sha256 does not match manifest.json")
        env_publisher = str(envelope.get("publisher") or "")
        if env_publisher and env_publisher != str(meta.get("publisher") or ""):
            raise ValueError("envelope publisher does not match the manifest")

        key_b64 = str(envelope.get("publisher_key_b64") or "")
        envelope_signed = bool(key_b64) and verify_sig(manifest_bytes, sig_b64, key_b64)
        pinned_keys = [k for pub, k in pins.items()
                       if pub.lower() == str(meta.get("publisher") or "").lower()]
        pinned = bool(pinned_keys) and any(verify_sig(manifest_bytes, sig_b64, k)
                                           for k in pinned_keys)
        return {
            "artifact": artifact.name,
            "name": meta.get("name"), "version": meta.get("version"),
            "publisher": meta.get("publisher"),
            "format": manifest.get("format"),
            "artifact_format": envelope.get("artifact_format"),
            "exported_by": str(envelope.get("exported_by") or ""),
            "files_n": len(payload),
            "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "structure": "ok",
            "signed": envelope_signed,
            "pinned": pinned,
            "verdict": "verified" if (envelope_signed and pinned) else
                       ("signature-ok-not-pinned" if envelope_signed else "signature-failed"),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify a TGS-4 .tskill artifact")
    ap.add_argument("artifact", help="path to the .tskill file")
    ap.add_argument("--pin", action="append", default=[],
                    metavar="publisher=key_b64",
                    help="pin a publisher key (repeatable); verdict 'verified' "
                         "requires a pin that matches the signature")
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    args = ap.parse_args()
    pins = {}
    for p in args.pin:
        pub, _, key = p.partition("=")
        if not pub or not key:
            print("error: --pin expects publisher=key_b64", file=sys.stderr)
            return 1
        pins[pub] = key
    try:
        report = verify(pathlib.Path(args.artifact), pins)
    except (ValueError, OSError, zipfile.BadZipFile, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2)
          if args.json else
          " | ".join(f"{k}={report[k]}" for k in ("name", "version", "publisher",
                                                  "files_n", "signed", "pinned", "verdict")))
    return 0 if report["verdict"] == "verified" else 2


if __name__ == "__main__":
    sys.exit(main())
