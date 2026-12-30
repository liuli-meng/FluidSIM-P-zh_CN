# -*- coding: utf-8 -*-
"""Fail the build when generated artifacts drift from the shipped baseline.

Run after build_all_zh.py, from any directory:
    python verify_expected_outputs.py

If the localization is intentionally changed, rebuild, inspect/test the new
binaries, then update expected_outputs.json with their tested SHA-256 values.
"""
import hashlib
import json
import pathlib
import sys

from zh_paths import BASE_DIR

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MANIFEST = HERE / "expected_outputs.json"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    spec = json.loads(MANIFEST.read_text(encoding="utf-8"))
    outputs = spec["outputs"]
    failures = []
    for rel, expected in outputs.items():
        parts = pathlib.PurePosixPath(rel).parts
        path = BASE_DIR.joinpath(*parts[2:])
        if not path.is_file():
            failures.append("%s: missing" % rel)
            continue
        actual_size = path.stat().st_size
        actual_hash = sha256(path)
        if actual_size != expected["size"] or actual_hash != expected["sha256"]:
            failures.append(
                "%s:\n    expected %d %s\n    actual   %d %s"
                % (rel, expected["size"], expected["sha256"], actual_size, actual_hash)
            )
        else:
            print("OK  %-52s %d bytes  %s" % (rel, actual_size, actual_hash[:16]))
    if failures:
        print("\nBUILD DRIFT DETECTED (%d of %d outputs differ):" % (len(failures), len(outputs)))
        print("\n".join(failures))
        print("The build would regress tested resources/layout/font fixes. Refusing to report success.")
        return 1
    print("\nALL %d OUTPUTS MATCH THE TESTED BASELINE BYTE-FOR-BYTE." % len(outputs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
