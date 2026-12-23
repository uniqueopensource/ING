"""Install exactly the downloaded package into a disposable Conda prefix and test."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

CHANNEL = "https://conda.anaconda.org/conda-forge"
VERSION = "0.1.2"


def invoke(argv, *, cwd, expected=0, timeout=180):
    result = subprocess.run(
        [str(arg) for arg in argv],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode != expected:
        raise RuntimeError(
            f"Expected exit {expected}, got {result.returncode}: "
            f"{result.stderr}\n{result.stdout}"
        )
    return result.stdout


def verify_artifact(output):
    packages = list(output.glob("uniqueoss-ing-0.1.2-*.conda"))
    if len(packages) != 1:
        raise RuntimeError("Expected exactly one built Conda package")
    package = packages[0]
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    recorded = (output / "SHA256SUMS").read_text(encoding="utf-8").split()
    if recorded != [digest, package.name]:
        raise RuntimeError("Package checksum or filename mismatch")
    return package, digest


def installed_checks(version, *, expected_python, package_sha, package_name):
    import ing
    prefix = Path(sys.prefix).resolve()
    records = list((prefix / "conda-meta").glob("uniqueoss-ing-0.1.2-*.json"))
    if len(records) != 1:
        raise RuntimeError("Missing or ambiguous Conda installation metadata")
    record = json.loads(records[0].read_text(encoding="utf-8"))
    assert record.get("name") == "uniqueoss-ing"
    assert record.get("version") == version
    assert record.get("subdir") == "noarch"
    assert record.get("fn") == package_name
    if record.get("sha256"):
        assert record["sha256"] == package_sha
    assert Path(ing.__file__).resolve().is_relative_to(prefix)
    assert ".".join(map(str, sys.version_info[:2])) == expected_python
    cli = shutil.which("ing")
    assert cli and Path(cli).resolve().is_relative_to(prefix)

    with tempfile.TemporaryDirectory(prefix="ing-conda-smoke-") as path:
        root = Path(path)
        project = root / "My files – 数据"
        project.mkdir()
        manifest, baseline, plan = project / "work.ing", root / "baseline.json", root / "plan.json"

        def run(*args, expected=0):
            return invoke([cli, *args], cwd=root, expected=expected, timeout=30)

        assert version in run("--version")
        run("doctor")
        run("init", "--project", "conda-smoke", "--out", manifest)
        run("validate", manifest)
        (project / "report.txt").write_text("Initial local work", encoding="utf-8")
        run("snapshot", manifest, "--out", baseline)
        run("verify", baseline)
        run("plan", baseline, manifest, "--format", "json", "--out", plan)
        assert json.loads(plan.read_text(encoding="utf-8"))["counts"] == {
            "redo": 0, "reuse": 1, "review": 0
        }
        run("check-plan", baseline, manifest, plan)
        before = plan.read_bytes()
        run("plan", baseline, manifest, "--format", "json", "--out", plan, expected=2)
        assert plan.read_bytes() == before
        (project / "report.txt").write_text("Changed local work", encoding="utf-8")
        run("check-plan", baseline, manifest, plan, expected=5)

    print(json.dumps({
        "status": "PASS",
        "platform": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "version": version,
        "package_sha256": package_sha,
        "package": package_name,
        "installed_by": "micromamba",
        "checks": "noarch record, environment entrypoint, version, doctor, init, validate, snapshot, verify, plan/check-plan, no overwrite, stale evidence",
        "scope": "CLI only; desktop GUI not qualified",
    }, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--python", required=True, choices=["3.10", "3.13"])
    parser.add_argument("--installed", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    output = args.output.resolve(strict=True)
    package, digest = verify_artifact(output)
    if args.installed:
        installed_checks(VERSION, expected_python=args.python, package_sha=digest, package_name=package.name)
        return
    executable = shutil.which("micromamba")
    if not executable:
        raise RuntimeError("Pinned micromamba is not installed")
    with tempfile.TemporaryDirectory(prefix="ing-conda-qualification-") as temp:
        prefix = Path(temp) / "env"
        # Use verified artifact's exact filename; do not resolve ING from any public channel.
        print(invoke([
            executable, "create", "--yes", "--prefix", prefix,
            "--override-channels", "--strict-channel-priority", "--channel", CHANNEL,
            f"python={args.python}", str(package),
        ], cwd=temp, timeout=900), file=sys.stderr)
        output_text = invoke([
            executable, "run", "--prefix", prefix, "python",
            Path(__file__).resolve(), str(output), "--python", args.python, "--installed",
        ], cwd=temp, timeout=180)
        # The output is a machine-readable evidence document, not a release claim.
        evidence = json.loads(output_text)
        assert evidence["status"] == "PASS"
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
