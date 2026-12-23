"""Test the actual package-manager-installed ing executable, outside its source."""
from pathlib import Path
import argparse
import json
import subprocess
import tempfile

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cli", type=Path)
    args = parser.parse_args()
    cli = args.cli.absolute()
    if not cli.is_file():
        raise RuntimeError("Installed ing executable not found")
    with tempfile.TemporaryDirectory(prefix="ing-native-smoke-") as tmp:
        root = Path(tmp)
        project = root / "My files – 数据"
        project.mkdir()
        manifest = project / "work.ing"
        baseline = root / "baseline.json"
        plan = root / "plan.json"

        def run(*arguments, expected=0):
            result = subprocess.run(
                [str(cli), *map(str, arguments)], cwd=root, capture_output=True,
                text=True, encoding="utf-8", timeout=30
            )
            if result.returncode != expected:
                raise RuntimeError(f"Expected {expected}, got {result.returncode}: {result.stderr}")
            return result.stdout

        assert "0.1.2" in run("--version")
        run("doctor")
        run("init", "--project", "package-smoke", "--out", manifest)
        run("validate", manifest)
        (project / "report.txt").write_text("Initial work", encoding="utf-8")
        run("snapshot", manifest, "--out", baseline)
        run("verify", baseline)
        run("plan", baseline, manifest, "--format", "json", "--out", plan)
        assert json.loads(plan.read_text(encoding="utf-8"))["counts"] == {
            "reuse": 1, "redo": 0, "review": 0
        }
        run("check-plan", baseline, manifest, plan)
        before = plan.read_bytes()
        run("plan", baseline, manifest, "--format", "json", "--out", plan, expected=2)
        assert plan.read_bytes() == before
        (project / "report.txt").write_text("Changed work", encoding="utf-8")
        run("check-plan", baseline, manifest, plan, expected=5)
    print("PASS: installed CLI, Unicode absolute paths, local baseline, plan, no overwrite, stale evidence (CLI only)")

if __name__ == "__main__":
    main()
