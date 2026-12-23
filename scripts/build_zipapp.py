"""Build a portable, dependency-free zipapp from this trusted checkout."""
import argparse
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
args = parser.parse_args()
entries = {"__main__.py": b"import sys\nif sys.version_info < (3, 10):\n    raise SystemExit('ING requires Python 3.10 or newer')\nfrom ing.cli import main\nraise SystemExit(main())\n",
           "LICENSE": (root / "LICENSE").read_bytes()}
for f in sorted((root / "src" / "ing").rglob("*")):
    if f.is_file() and f.suffix in {".py", ".json"} and "__pycache__" not in f.parts:
        entries[f.relative_to(root / "src").as_posix()] = f.read_bytes()
with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
    for name, content in sorted(entries.items()):
        info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        archive.writestr(info, content)
