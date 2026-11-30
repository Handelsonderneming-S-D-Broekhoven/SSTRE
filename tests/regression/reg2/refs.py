# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Reference manifests and verified copies of an accepted, immutable build.

The reference build (for example 0.1.0-preview4.1) is never written to. A test runtime is a COPY made by
copy_tree(), which hashes the source while it streams (detects a drifting source), writes only below a
destination that is outside every protected root, and re-verifies the copy. The manifest instance is local
(it lists hashes of a build that contains user-supplied game data); only its schema is published.

Verification modes: 'quick' compares presence and size (stat only, no file reads: safe during a quiet-mode
measurement), 'full' hashes every file (SHA-256).
"""
from __future__ import annotations

import fnmatch
import hashlib
import os
import re
from pathlib import Path

from .common import read_json, sha256_text, utc_now, write_json

_LINE = re.compile(r"^([0-9a-fA-F]{64})\s[ *](.+)$")


class NotConfigured(RuntimeError):
    pass


def protected_roots() -> list[Path]:
    """Protected (immutable reference) roots come only from local configuration: the SSTRE_REG2_PROTECTED
    environment variable (os.pathsep separated). There is no built-in default; unset means ref-copy refuses."""
    env = os.environ.get("SSTRE_REG2_PROTECTED", "")
    roots = [Path(r) for r in env.split(os.pathsep) if r.strip()]
    if not roots:
        raise NotConfigured("protected root not configured (set SSTRE_REG2_PROTECTED)")
    return roots


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p)))


def is_within(path, root) -> bool:
    a, b = _norm(path), _norm(root)
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def is_protected(path) -> bool:
    return any(is_within(path, r) for r in protected_roots())


def parse_listing(text: str) -> list[tuple[str, str]]:
    """Parse 'sha256sum' output ('<hash> *./relative/path'). Returns [(sha256, posix relative path)]."""
    out = []
    for ln in text.splitlines():
        ln = ln.strip().lstrip("\ufeff")
        if not ln:
            continue
        m = _LINE.match(ln)
        if not m:
            raise ValueError(f"unparseable checksum line: {ln[:60]!r}")
        rel = m.group(2).replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        if rel.startswith("/") or ".." in rel.split("/"):
            raise ValueError(f"unsafe path in listing: {rel!r}")
        out.append((m.group(1).lower(), rel))
    return out


def snapshot(listing_path, root, reference_id: str, build_label: str, version: int = 1,
             accepted_by: str = "", mutable_globs=(), supersedes: str = "") -> dict:
    """Build a manifest from an accepted checksum listing. Reads only stat() of the build (sizes): no file
    contents are read. Files named by the listing but missing under root raise (the listing is the truth)."""
    text = Path(listing_path).read_text(encoding="utf-8-sig")
    entries = parse_listing(text)
    rootp = Path(root)
    files, total, missing = [], 0, []
    for sha, rel in sorted(entries, key=lambda e: e[1].lower()):
        fp = rootp / rel
        try:
            size = fp.stat().st_size
        except OSError:
            missing.append(rel)
            continue
        files.append({"path": rel, "sha256": sha, "size": size})
        total += size
    if missing:
        raise FileNotFoundError(f"{len(missing)} listed file(s) missing under the reference root, first: {missing[0]}")
    man = {
        "schema_version": 1, "kind": "sstre-reference-manifest", "reference_id": reference_id,
        "manifest_version": version, "build_label": build_label, "created_utc": utc_now(),
        "hash_algo": "sha256", "immutable": True,
        "source_listing_sha256": sha256_text(text), "file_count": len(files), "total_bytes": total, "files": files,
    }
    if accepted_by:
        man["accepted_by"] = accepted_by
    if supersedes:
        man["supersedes"] = supersedes
    if mutable_globs:
        man["mutable_globs"] = list(mutable_globs)
    return man


def _is_mutable(rel: str, globs) -> bool:
    rel = rel.replace("\\", "/")
    return any(fnmatch.fnmatch(rel, g) for g in globs)


def _select(manifest: dict, only_prefix: str = "") -> list[dict]:
    pre = only_prefix.replace("\\", "/")
    return [f for f in manifest["files"] if not pre or f["path"].startswith(pre)]


def verify_tree(manifest: dict, directory, mode: str = "quick", only_prefix: str = "", strip_prefix: str = "",
                check_extra: bool = True) -> dict:
    """Compare a directory with the manifest. strip_prefix: the directory is a subset copy whose root corresponds
    to manifest path prefix 'strip_prefix' (for example a per-game folder copied to its own runtime)."""
    if mode not in ("quick", "full"):
        raise ValueError("mode must be 'quick' or 'full'")
    d = Path(directory)
    globs = manifest.get("mutable_globs", [])
    missing, mismatched, mutable_changed = [], [], []
    checked = 0
    expected_rel = set()
    for f in _select(manifest, only_prefix):
        rel = f["path"]
        local = rel[len(strip_prefix):] if strip_prefix and rel.startswith(strip_prefix) else rel
        expected_rel.add(local)
        fp = d / local
        mutable = _is_mutable(rel, globs)
        try:
            st = fp.stat()
        except OSError:
            (mutable_changed if mutable else missing).append(rel)
            continue
        checked += 1
        bad = False
        if "size" in f and st.st_size != f["size"]:
            bad = True
        elif mode == "full":
            h = hashlib.sha256()
            with open(fp, "rb") as fh:
                for blk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(blk)
            bad = h.hexdigest() != f["sha256"]
        if bad:
            (mutable_changed if mutable else mismatched).append(rel)
    extra = []
    if check_extra and d.is_dir():
        for dp, _dn, fns in os.walk(d):
            for fn in fns:
                rel = os.path.relpath(os.path.join(dp, fn), d).replace("\\", "/")
                if rel not in expected_rel and not _is_mutable(strip_prefix + rel, globs) and not _is_mutable(rel, globs):
                    extra.append(rel)
    ok = not missing and not mismatched
    return {"ok": ok, "mode": mode, "reference_id": manifest.get("reference_id"),
            "manifest_version": manifest.get("manifest_version"), "checked": checked,
            "missing": missing[:50], "missing_count": len(missing),
            "mismatched": mismatched[:50], "mismatched_count": len(mismatched),
            "mutable_changed": mutable_changed[:50], "extra_count": len(extra), "extra": extra[:20]}


class RefusedCopy(Exception):
    pass


def check_copy_target(src, dst) -> None:
    protected_roots()          # raises NotConfigured: never copy unprotected
    if is_protected(dst):
        raise RefusedCopy(f"destination is inside a protected reference root: {dst}")
    if is_within(dst, src) or is_within(src, dst):
        raise RefusedCopy("source and destination must not contain each other")


def copy_tree(manifest: dict, src, dst, only_prefix: str = "", strip_prefix: str = "", update: bool = False,
              full_verify: bool = True) -> dict:
    """Copy the manifest's files from src (read-only use) to dst, verifying each against the manifest hash while
    streaming. A source file whose hash differs from the manifest aborts the copy (the reference drifted).
    dst must be absent or empty unless update=True (then only missing/different files are copied)."""
    src, dst = Path(src), Path(dst)
    check_copy_target(src, dst)
    if dst.exists() and any(dst.iterdir()) and not update:
        raise RefusedCopy(f"destination is not empty (use update): {dst}")
    copied = skipped = nbytes = 0
    for f in _select(manifest, only_prefix):
        rel = f["path"]
        local = rel[len(strip_prefix):] if strip_prefix and rel.startswith(strip_prefix) else rel
        s, t = src / rel, dst / local
        if update and t.is_file() and t.stat().st_size == f.get("size", -1):
            skipped += 1
            continue
        t.parent.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256()
        tmp = t.with_name(t.name + ".reg2tmp")
        with open(s, "rb") as fi, open(tmp, "wb") as fo:
            for blk in iter(lambda: fi.read(1 << 20), b""):
                h.update(blk)
                fo.write(blk)
                nbytes += len(blk)
        if h.hexdigest() != f["sha256"]:
            tmp.unlink(missing_ok=True)
            raise RefusedCopy(f"source file differs from the manifest (reference drifted?): {rel}")
        os.replace(tmp, t)
        copied += 1
    v = verify_tree(manifest, dst, "full" if full_verify else "quick", only_prefix, strip_prefix, check_extra=False)
    return {"copied": copied, "skipped": skipped, "bytes": nbytes, "verify": v, "ok": v["ok"]}


def load_manifest(path) -> dict:
    return read_json(path)


def save_manifest(man: dict, path) -> None:
    if Path(path).exists():
        raise FileExistsError(f"manifest versions are immutable; refusing to overwrite {path}")
    write_json(path, man)
