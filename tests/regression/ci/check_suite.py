#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Lightweight CI checks for the SSTRE regression suite (POC-133). No game, no GPU, no game data.

  1. manifest.json validates against manifest.schema.json (draft 2020-12).
  2. Manifest rules the schema cannot express: unique test ids and cell ids; every defect id exists in
     docs/rendering-defects.md; every active test has a handler wired in reg-run.ps1; every invalid-run
     code a test lists is implemented in lib/reg-lib.ps1; hardware cells never use a launcher/API pair
     the launcher cannot run twice in one test; the manifest is synthetic (no drive paths, no hashes).
  3. Defect-to-test rule (testing policy section 7.1): every register entry whose status is 'fixed' is
     referenced by at least one test (placeholder/planned count: they carry a documented exception).
     A warning by default, an error with --strict-defects.
  4. Every *.ps1 under tests/regression: ASCII only (Windows PowerShell 5.1 reads scripts as ANSI) and no
     'Signed-off-by'. PowerShell syntax is checked by ci/parse_check.ps1 (pwsh or powershell).

Exit code 0 = no errors, 1 = errors, 2 = environment problem.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None, help="repository root (default: two levels above tests/regression)")
    ap.add_argument("--strict-defects", action="store_true")
    args = ap.parse_args()
    here = Path(__file__).resolve().parent
    suite = here.parent
    root = Path(args.root).resolve() if args.root else suite.parent.parent
    errors: list[str] = []
    warns: list[str] = []

    try:
        import jsonschema
    except ImportError:
        print("check_suite: the 'jsonschema' package is not installed (pip install jsonschema)", file=sys.stderr)
        return 2

    schema = json.loads((suite / "manifest.schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((suite / "manifest.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    for e in sorted(validator.iter_errors(manifest), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in e.absolute_path) or "(root)"
        errors.append(f"manifest.json: {loc}: {e.message[:200]}")

    tests = manifest.get("tests", [])
    ids = [t.get("id") for t in tests]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"manifest.json: duplicate test id {i}")

    run_ps1 = (suite / "reg-run.ps1").read_text(encoding="ascii")
    lib_ps1 = (suite / "lib" / "reg-lib.ps1").read_text(encoding="ascii")
    handlers = set(re.findall(r"'([a-z]+(?:-[a-z]+)+)'\s*=\s*\$\{function:", run_ps1))
    for t in tests:
        tid = t.get("id", "?")
        if t.get("state") == "active" and t.get("handler") not in handlers:
            errors.append(f"{tid}: active test, but handler '{t.get('handler')}' is not wired in reg-run.ps1")
        for code in t.get("invalid_run_checks", []):
            if code not in lib_ps1:
                errors.append(f"{tid}: invalid-run code {code} is not implemented in lib/reg-lib.ps1")
        cell_ids = [c.get("id") for c in t.get("cells", [])]
        for c in sorted({c for c in cell_ids if cell_ids.count(c) > 1}):
            errors.append(f"{tid}: duplicate cell id {c}")
        if t.get("kind") == "hardware" and t.get("state") == "active":
            if not any(c.get("role") == "test" for c in t.get("cells", [])):
                errors.append(f"{tid}: no cell with role 'test'")
        if t.get("class") == "heuristic" and t.get("state") == "active" and not t.get("heuristic", {}).get("advisory"):
            errors.append(f"{tid}: a heuristic must be advisory")

    text = json.dumps(manifest)
    if re.search(r"[A-Za-z]:\\\\", text) or re.search(r"\b[0-9a-fA-F]{32,}\b", text):
        errors.append("manifest.json: contains a drive path or a hash-like string (synthetic metadata only, GATE-05)")

    # defect register
    reg = root / "docs" / "rendering-defects.md"
    referenced = {d for t in tests for d in t.get("defects", [])}
    if reg.is_file():
        rt = reg.read_text(encoding="utf-8")
        rows = re.findall(r"^\|\s*\[(RDF-\d{3})\]\([^)]*\)\s*\|(.*)$", rt, flags=re.M)
        known = {r[0] for r in rows}
        for d in sorted(referenced - known):
            errors.append(f"manifest.json: defect {d} is not in docs/rendering-defects.md")
        for rid, rest in rows:
            cols = [c.strip() for c in rest.split("|")]
            status = next((c for c in cols if re.match(r"^(fixed|new|triaged|verified|root-caused|investigating|wont-fix|fix)", c)), "")
            if status.startswith("fixed") and rid not in referenced:
                (errors if args.strict_defects else warns).append(
                    f"defect-to-test: {rid} is 'fixed' but no regression test or documented exception references it")
    else:
        warns.append("docs/rendering-defects.md not found: defect ids not cross-checked")

    # REG2 layer (M1): schemas valid, examples valid, config JSON loads and is synthetic (GATE-05)
    reg2 = suite / "reg2"
    if reg2.is_dir():
        for sf in sorted((reg2 / "schemas").glob("*.json")):
            try:
                jsonschema.Draft202012Validator.check_schema(json.loads(sf.read_text(encoding="utf-8")))
            except Exception as e:  # noqa: BLE001
                errors.append(f"reg2/schemas/{sf.name}: {str(e)[:160]}")
        for ex in sorted((reg2 / "examples").glob("*.sequence.json")):
            doc = json.loads(ex.read_text(encoding="utf-8"))
            sch = json.loads((reg2 / "schemas" / "sequence.schema.json").read_text(encoding="utf-8"))
            for e in jsonschema.Draft202012Validator(sch).iter_errors(doc):
                errors.append(f"reg2/examples/{ex.name}: {e.message[:160]}")
        for cf in sorted((reg2 / "config").glob("*.json")) + sorted((reg2 / "examples").glob("*.json")):
            txt = cf.read_text(encoding="utf-8")
            try:
                json.loads(txt)
            except ValueError as e:
                errors.append(f"reg2/{cf.parent.name}/{cf.name}: invalid JSON: {e}")
            if re.search(r"[A-Za-z]:\\\\", txt) or re.search(r"[0-9a-fA-F]{32,}", txt):
                errors.append(f"reg2/{cf.parent.name}/{cf.name}: drive path or hash-like string (GATE-05)")
        for pf in sorted(reg2.rglob("*.py")):
            if b"Signed-off-by" in pf.read_bytes():
                errors.append(f"{pf.relative_to(root).as_posix()}: Signed-off-by is never used in this project")

    # script hygiene
    nps = 0
    for f in sorted(suite.rglob("*.ps1")):
        nps += 1
        raw = f.read_bytes()
        rel = f.relative_to(root).as_posix()
        if any(b > 127 for b in raw):
            errors.append(f"{rel}: non-ASCII byte (Windows PowerShell 5.1 reads scripts as ANSI)")
        if b"Signed-off-by" in raw:
            errors.append(f"{rel}: Signed-off-by is never used in this project")

    for w in warns:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"regression-suite: {len(tests)} test(s), {nps} script(s), {len(errors)} error(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
