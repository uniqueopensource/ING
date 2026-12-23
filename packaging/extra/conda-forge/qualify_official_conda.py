"""Supplemental Windows test of original noarch package using official Conda."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import platform
import sys
import tempfile

from qualify import CHANNEL, VERSION, installed_checks, invoke, verify_artifact

# Artifact from original run 51341368252 (build passed; Windows micromamba failed).
PACKAGE_NAME = "uniqueoss-ing-0.1.2-pyh7511447_0.conda"
PACKAGE_SHA256 = "9b8720425e5c707848e6363483425646a84cc60f61aecf16827641d2e81d7984"
CONDA_VERSION = "26.10.0"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--python", required=True, choices=["3.10", "3.13"])
    parser.add_argument("--installed", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if platform.system() != "Windows":
        raise RuntimeError("Supplemental workflow targets Windows only")
    output = args.output.resolve(strict=True)
    package, digest = verify_artifact(output)
    if package.name != PACKAGE_NAME or digest != PACKAGE_SHA256:
        raise RuntimeError("Package does not match the original qualified artifact digest")

    if args.installed:
        # Reuse the exact installed CLI smoke test, including absolute Unicode paths,
        # no-overwrite and stale-evidence checks. Only normalize installer provenance.
        evidence_stream = io.StringIO()
        with redirect_stdout(evidence_stream):
            installed_checks(
                VERSION, expected_python=args.python,
                package_sha=digest, package_name=package.name
            )
        evidence = json.loads(evidence_stream.getvalue())
        evidence["installed_by"] = f"conda {CONDA_VERSION}"
        evidence["original_artifact_run"] = 51341368252
        evidence["micromamba_windows_status"] = "unresolved (original Unicode argument failure)"
        print(json.dumps(evidence, indent=2))
        return

    conda = [sys.executable, "-m", "conda"]
    with tempfile.TemporaryDirectory(prefix="ing-official-conda-") as temp:
        version = invoke([*conda, "--version"], cwd=temp).strip()
        if version != f"conda {CONDA_VERSION}":
            raise RuntimeError(f"Unexpected official Conda version: {version}")
        prefix = Path(temp) / "env"
        # Official Conda rejects mixed explicit filenames and ordinary specs. Install
        # its sole runtime dependency first, then the verified explicit local package.
        print(invoke([
            *conda, "create", "--yes", "--prefix", prefix,
            "--override-channels", "--strict-channel-priority", "--channel", CHANNEL,
            f"python={args.python}",
        ], cwd=temp, timeout=900), file=sys.stderr)
        print(invoke([
            *conda, "install", "--yes", "--prefix", prefix, str(package)
        ], cwd=temp, timeout=300), file=sys.stderr)
        result = invoke([
            *conda, "run", "--prefix", prefix, "python",
            Path(__file__).resolve(), str(output), "--python", args.python, "--installed",
        ], cwd=temp, timeout=180)
        evidence = json.loads(result)
        assert evidence["status"] == "PASS"
        assert evidence["installed_by"] == f"conda {CONDA_VERSION}"
        assert evidence["package_sha256"] == PACKAGE_SHA256
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
