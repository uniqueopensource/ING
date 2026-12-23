"""Run a real artifact smoke test from a different directory on each host."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
p = argparse.ArgumentParser()
p.add_argument("artifact", type=Path)
args = p.parse_args()
artifact = args.artifact.resolve(strict=True)
def run(*argv, expected=0, cwd):
    result = subprocess.run([sys.executable, str(artifact), *map(str, argv)], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8", timeout=30)
    if result.returncode != expected:
        raise RuntimeError(f"Expected {expected}, got {result.returncode}: {result.stderr}")
    return result.stdout
with tempfile.TemporaryDirectory(prefix="ing-portable-") as temporary:
    root = Path(temporary)
    folder = root / "My files – 数据"
    folder.mkdir()
    manifest = folder / "work.ing"
    baseline = root / "baseline.json"
    saved = root / "plan.json"
    assert "0.1.2" in run("--version", cwd=root)
    run("init", "--out", manifest, "--portable-output", cwd=root)
    (folder/"report.txt").write_text("Local work", encoding="utf-8")
    run("snapshot", manifest, "--out", baseline, "--portable-output", cwd=root)
    run("verify", baseline, cwd=root)
    run("plan", baseline, manifest, "--out", saved, "--format", "json", "--portable-output", cwd=root)
    assert json.loads(saved.read_text(encoding="utf-8"))["counts"] == {"redo":0,"reuse":1,"review":0}
    run("check-plan", baseline, manifest, saved, cwd=root)
    before = saved.read_bytes()
    run("plan", baseline, manifest, "--out", saved, "--format", "json", "--portable-output", expected=2, cwd=root)
    assert saved.read_bytes() == before
    (folder/"report.txt").write_text("Updated work", encoding="utf-8")
    run("check-plan", baseline, manifest, saved, expected=5, cwd=root)
print(json.dumps({"status":"PASS","platform":platform.system(),"architecture":platform.machine(),
                  "python":platform.python_version(),"artifact_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  "checked":"portable command, different working directory, Unicode/spaced folder, baseline, plan, no replacement, changed local evidence"},indent=2))
