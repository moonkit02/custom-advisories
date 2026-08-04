#!/usr/bin/env python3
"""Validate custom-advisories.json: schema, allowed enums, unique ids.
Exit 1 on any problem so a bad rule can't merge. `--fix` also rewrites the file
in canonical form (fixed key order + 2-space indent) so every commit is a clean diff.

Usage: python3 validate.py [custom-advisories.json] [--fix]
"""
import json, sys

ALLOWED_ECO = {"npm", "pip", "go", "maven", "rubygems", "composer", "rust", "nuget"}
SEVERITIES = {"critical", "high", "medium", "low"}
REQUIRED = ["id", "ecosystem", "package", "affected", "severity", "summary", "source"]
KEY_ORDER = ["id", "ecosystem", "package", "affected", "severity", "summary",
             "source", "cwe", "fixed", "references"]


def canon(r):
    out = {}
    for k in KEY_ORDER:
        if k in r:
            out[k] = r[k]
    for k in r:  # keep any extra keys, stable
        if k not in out:
            out[k] = r[k]
    return out


def main():
    args = sys.argv[1:]
    fix = "--fix" in args
    path = next((a for a in args if not a.startswith("-")), "custom-advisories.json")

    with open(path) as f:
        try:
            rules = json.load(f)
        except json.JSONDecodeError as e:
            print(f"FAIL: {path} is not valid JSON: {e}")
            sys.exit(1)

    if not isinstance(rules, list):
        print("FAIL: top-level must be a JSON array")
        sys.exit(1)

    errors, seen = [], {}
    for i, r in enumerate(rules):
        loc = f"[{i}] id={r.get('id', '?') if isinstance(r, dict) else '?'}"
        if not isinstance(r, dict):
            errors.append(f"{loc}: not an object")
            continue
        for k in REQUIRED:
            if not r.get(k):
                errors.append(f"{loc}: missing/empty required field '{k}'")
        eco = r.get("ecosystem")
        if eco and eco not in ALLOWED_ECO:
            errors.append(f"{loc}: bad ecosystem '{eco}' (allowed: {sorted(ALLOWED_ECO)})")
        sev = r.get("severity")
        if sev and sev not in SEVERITIES:
            errors.append(f"{loc}: bad severity '{sev}'")
        rid = r.get("id")
        if rid:
            if rid in seen:
                errors.append(f"{loc}: duplicate id (also at [{seen[rid]}])")
            else:
                seen[rid] = i

    if errors:
        print(f"FAIL: {len(errors)} problem(s) in {path}:")
        for e in errors:
            print("  - " + e)
        sys.exit(1)

    print(f"OK: {len(rules)} rules, {len(seen)} unique ids, all valid")

    if fix:
        with open(path, "w") as f:
            json.dump([canon(r) for r in rules], f, indent=2)
            f.write("\n")
        print("normalized: canonical key order + 2-space indent")


if __name__ == "__main__":
    main()
