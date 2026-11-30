# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Small shared helpers: JSON IO, UTC time, schema validation (jsonschema when available), hashing, priority."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA_DIR = HERE / "schemas"
CONFIG_DIR = HERE / "config"


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path):
    # utf-8-sig: PowerShell 5.1 'Set-Content -Encoding utf8' and Out-File write a BOM
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path, obj) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def sha256_file(path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_schema(name: str) -> dict:
    return read_json(SCHEMA_DIR / name)


def validate(doc, schema_name: str) -> list[str]:
    """Return a list of schema violations (empty = valid). Without the jsonschema package a single
    '<jsonschema ... skipped>' marker is returned (see has_error())."""
    try:
        import jsonschema
    except ImportError:
        return ["<jsonschema package not installed: validation skipped>"]
    v = jsonschema.Draft202012Validator(load_schema(schema_name))
    return [f"{'/'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message[:200]}"
            for e in sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))]


def lower_priority() -> None:
    """Run at below-normal priority (Windows) so analysis never competes with a measured game run (quiet mode)."""
    if sys.platform != "win32":
        try:
            os.nice(10)
        except Exception:
            pass
        return
    try:
        import ctypes
        BELOW_NORMAL = 0x00004000
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), BELOW_NORMAL)
    except Exception:
        pass


def has_error(problems: list[str]) -> bool:
    return any(not p.startswith("<jsonschema") for p in problems)
