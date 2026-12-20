#!/usr/bin/env python3
"""Fetch the web assets that are not committed to this repository.

This repository carries every source/config/Android file plus the 12 small
build-specific outputs of the static export (scripts/ci/out-static/), but
NOT the ~30 MB of binary web assets (MediaPipe model + WASM, environment
photos, PWA icons) and the hashed _next chunks. Those files are
byte-stable across builds of this source state, so CI restores them —
sha256-verified against scripts/ci/web-assets.sha256 — from the deployed
build of this very app (override the source with --base or the
WEB_ASSETS_BASE_URL workflow input).

Modes:
  mirror   Materialize the complete static build into out/: copies the
           committed build-specific files, then fetches the manifest
           entries. This is the CI path while src/ is not committed.
  source   Fetch only the public/-origin binaries into public/ (and
           favicon.ico into src/app/), before building from source via
           `npm run build:static`. Files already present with the right
           hash are skipped, so this is a no-op once the binaries are
           committed.

Exit code is non-zero if any asset cannot be fetched or verified.
"""
import argparse
import hashlib
import os
import shutil
import sys
import urllib.request

DEFAULT_BASE = "https://quest3-horizon-gaze-bw8q.zai-ai.site"

HERE = os.path.dirname(os.path.abspath(__file__))  # <repo>/scripts/ci
DEFAULT_ROOT = os.environ.get("QUEST3_SIM_ROOT") or os.path.dirname(
    os.path.dirname(HERE))
MANIFEST = os.path.join(HERE, "web-assets.sha256")
OUT_STATIC = os.path.join(HERE, "out-static")

RETRIES = 3
TIMEOUT_S = 600

# In source mode, this manifest path belongs at a different repo location.
SOURCE_PATH_MAP = {"favicon.ico": os.path.join("src", "app", "favicon.ico")}


def load_manifest():
    entries = []
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            digest, path = line.split(None, 1)
            path = path.lstrip("*").strip()
            entries.append((digest, path))
    if not entries:
        sys.exit(f"error: empty manifest {MANIFEST}")
    return entries


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(base, path, dest, expected):
    """Download base/path to dest unless dest already matches expected."""
    if os.path.exists(dest) and sha256_file(dest) == expected:
        return "cached"
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    tmp = dest + ".part"
    url = f"{base}/{path}"
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as resp, \
                    open(tmp, "wb") as out:
                shutil.copyfileobj(resp, out, 1 << 20)
            if sha256_file(tmp) != expected:
                raise RuntimeError("sha256 mismatch after download")
            os.replace(tmp, dest)
            return "fetched"
        except Exception as exc:  # noqa: BLE001 - report last error below
            last_err = exc
            if os.path.exists(tmp):
                os.remove(tmp)
            if attempt < RETRIES:
                print(f"  retry {attempt}/{RETRIES - 1} {path}: {exc}",
                      file=sys.stderr)
    raise RuntimeError(f"{url}: {last_err}")


def is_public_origin(path):
    """Assets that live under public/ in the source tree (needed for
    source-mode builds; everything else is produced by `next build`)."""
    return path.startswith(("mediapipe/", "img/", "icons/")) or \
        path == "favicon.ico"


def run_mirror(base, root):
    out_dir = os.path.join(root, "out")
    # 1) committed build-specific files (index.html, RSC payloads,
    #    build-ID manifests — everything that is not byte-stable)
    count = 0
    for dirpath, _dirnames, filenames in os.walk(OUT_STATIC):
        for name in filenames:
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, OUT_STATIC)
            dst = os.path.join(out_dir, rel)
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
            count += 1
    print(f"out-static: copied {count} committed build files -> out/")
    # 2) byte-stable assets from the deployed build
    failures = []
    for expected, path in load_manifest():
        try:
            status = fetch(base, path, os.path.join(out_dir, path), expected)
            print(f"  {status:8} {path}")
        except RuntimeError as exc:
            print(f"  FAILED   {path}: {exc}", file=sys.stderr)
            failures.append(path)
    if failures:
        sys.exit(f"error: {len(failures)} asset(s) failed: {failures}")
    print(f"mirror complete: out/ holds the full static build "
          f"({count} committed + {len(load_manifest())} verified assets)")


def run_source(base, root):
    entries = [(d, p) for d, p in load_manifest() if is_public_origin(p)]
    failures = []
    for expected, path in entries:
        rel = SOURCE_PATH_MAP.get(path, os.path.join("public", path))
        try:
            status = fetch(base, path, os.path.join(root, rel), expected)
            print(f"  {status:8} {path} -> {rel}")
        except RuntimeError as exc:
            print(f"  FAILED   {path}: {exc}", file=sys.stderr)
            failures.append(path)
    if failures:
        sys.exit(f"error: {len(failures)} asset(s) failed: {failures}")
    print(f"source-mode assets ready ({len(entries)} files, "
          f"hash-verified or cached)")


def main():
    parser = argparse.ArgumentParser(
        description="Restore hash-verified web assets for the Android build.")
    parser.add_argument("--mode", choices=["mirror", "source"], required=True)
    parser.add_argument("--base", default=DEFAULT_BASE,
                        help="base URL of the deployed build "
                             f"(default: {DEFAULT_BASE})")
    parser.add_argument("--root", default=DEFAULT_ROOT,
                        help="repo root (default: auto-detected)")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    if args.mode == "mirror":
        run_mirror(base, args.root)
    else:
        run_source(base, args.root)


if __name__ == "__main__":
    main()
