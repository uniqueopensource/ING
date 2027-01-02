"""ING command line. All execution and file mutation beyond explicit output are out of scope."""
from __future__ import annotations

import argparse
import json
from importlib.resources import files
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .engine import capture, check_plan, plan, verify_snapshot
from .model import MAX_SNAPSHOT_BYTES, IngError, digest, load, order, validate
from .report import html_report, text_report


def json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"


def emit(content: str, out: str | None, portable_output: bool = False) -> None:
    if not out:
        # Encode explicitly rather than relying on a legacy Windows code page.
        sys.stdout.buffer.write(content.encode("utf-8"))
        return
    path = Path(out)
    directory = path.parent.resolve(strict=True)
    destination = directory / path.name
    if destination.exists() or destination.is_symlink():
        raise IngError(f"Refusing to overwrite {destination.name}")
    if portable_output:
        # Explicit compatibility mode for filesystems without hard link support.
        # Exclusive creation prevents replacement; interruption can leave an
        # incomplete new file. Do not silently delete or overwrite it.
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
        try:
            fd = os.open(destination, flags, 0o600)
        except FileExistsError as exc:
            raise IngError(f"Refusing to overwrite {destination.name}") from exc
        with os.fdopen(fd, "wb") as stream:
            stream.write(content.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        return
    # Atomic, no-replace same-filesystem publication. If hard links are
    # not supported, the command fails without changing the destination.
    f, temp = tempfile.mkstemp(prefix=".ing-", suffix=".tmp", dir=directory)
    tmp = Path(temp)
    try:
        with os.fdopen(f, "wb") as stream:
            stream.write(content.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.link(tmp, destination)
    except FileExistsError as exc:
        raise IngError(f"Refusing to overwrite {destination.name}") from exc
    except OSError as exc:
        raise IngError(f"Could not publish the new output atomically; use stdout or explicitly select --portable-output if hard links are unsupported: {exc.strerror}") from exc
    finally:
        tmp.unlink(missing_ok=True)


def workspace(manifest_path: str, root: str | None) -> Path:
    """Use the manifest's folder by default, regardless of the shell directory."""
    return Path(root) if root is not None else Path(manifest_path).absolute().parent


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ing",description="ING: verify locally reusable work after declared requirements change.")
    p.add_argument("--version",action="version",version=f"ING {__version__}")
    subs = p.add_subparsers(dest="command",required=True)
    init = subs.add_parser("init",help="Create a minimal starter manifest, without running anything")
    init.add_argument("--project",default="mywork")
    init.add_argument("--out",help="New file path; never overwrites")
    schema = subs.add_parser("schema",help="Export a versioned JSON Schema")
    schema.add_argument("name",choices=["manifest","snapshot","plan"])
    schema.add_argument("--out",help="New output file; defaults to stdout")
    v = subs.add_parser("validate",help="Validate and normalize a .ing document")
    v.add_argument("manifest")
    v.add_argument("--normalized",action="store_true")
    v.add_argument("--out",help="New output file")
    s = subs.add_parser("snapshot",help="Capture an explicitly produced baseline and artifact checks")
    s.add_argument("manifest")
    s.add_argument("--root",help="Trusted local workspace root; defaults to manifest folder")
    s.add_argument("--label",help="Optional plain-text label such as a date or commit SHA")
    s.add_argument("--out",help="New snapshot file; defaults to stdout")
    verify = subs.add_parser("verify",help="Verify snapshot structure and checksum (not authenticity)")
    verify.add_argument("snapshot")
    compare = subs.add_parser("plan",help="Classify reuse, redo and review; does not execute tasks")
    compare.add_argument("snapshot")
    compare.add_argument("manifest")
    compare.add_argument("--root",help="Defaults to manifest folder")
    compare.add_argument("--format",choices=["text","json","html"],default="text")
    compare.add_argument("--out",help="New report path; defaults to stdout")
    compare.add_argument("--exit-zero",action="store_true",help="Exit 0 when the plan was made, whatever its result; real errors still exit 2")
    chk = subs.add_parser("check-plan", help="Recompute a saved JSON plan against current local evidence")
    chk.add_argument("snapshot")
    chk.add_argument("manifest")
    chk.add_argument("saved_plan")
    chk.add_argument("--root",help="Defaults to manifest folder")
    doctor = subs.add_parser("doctor",help="Check the local Python runtime and selected folder")
    doctor.add_argument("--root",help="Local folder to check; defaults to the current folder")
    ui = subs.add_parser("ui",help="Open the optional local graphical interface")
    ui.add_argument("manifest",nargs="?")
    for command in (init, schema, v, s, compare):
        command.add_argument("--portable-output", action="store_true", help="Use exclusive new-file creation on filesystems without hard links (not crash-atomic)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "doctor":
            from .health import health
            result=health(args.root)
            emit(json_text(result),None)
            return 0 if result["python_supported"] and result["workspace_readable"] else 2
        if args.command == "ui":
            from .desktop import launch
            return launch(args.manifest)
        if args.command == "init":
            document = validate({"format":"ing/1", "project":args.project,
                "requirements":[{"id":"r1","text":"Define the output requirement."}],
                "sources":[], "tasks":[{"id":"task1","title":"Create report","requirements":["r1"],
                    "sources":[],"depends_on":[],"artifact":"report.txt","checks":[{"kind":"nonempty"}]}]})
            emit(json_text(document),args.out,args.portable_output)
            return 0
        if args.command == "schema":
            content = files("ing").joinpath("schemas", args.name + ".schema.json").read_text(encoding="utf-8")
            emit(content,args.out,args.portable_output)
            return 0
        if args.command == "validate":
            m=validate(load(args.manifest))
            if args.normalized:
                content=json_text(m)
            else:
                content=json_text({"format":m["format"],"project":m["project"],"requirements":len(m["requirements"]),
                    "sources":len(m["sources"]),"tasks":len(m["tasks"]),"order":order(m["tasks"]),"sha256":digest(m)})
            emit(content,args.out,args.portable_output)
            return 0
        if args.command == "snapshot":
            captured=capture(load(args.manifest),workspace(args.manifest,args.root),label=args.label)
            content=json_text(captured)
            if len(content.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
                raise IngError("Snapshot exceeds 64 MiB; split the project")
            emit(content,args.out,args.portable_output)
            return 4 if any(x["status"] != "verified" for x in captured["tasks"].values()) else 0
        if args.command == "verify":
            checked=verify_snapshot(load(args.snapshot,MAX_SNAPSHOT_BYTES))
            emit(json_text({"status":"checksum_and_structure_valid","sha256":checked["snapshot_sha256"],
                            "note":"A trusted local baseline is required; this is not proof of authenticity."}),None)
            return 0
        if args.command == "check-plan":
            result = check_plan(load(args.saved_plan,MAX_SNAPSHOT_BYTES), load(args.snapshot,MAX_SNAPSHOT_BYTES), load(args.manifest), workspace(args.manifest,args.root))
            emit(json_text(result),None)
            return 0 if result["status"] == "matches_current_evidence" else 5
        if args.command == "plan":
            result=plan(load(args.snapshot,MAX_SNAPSHOT_BYTES),load(args.manifest),workspace(args.manifest,args.root))
            content = {"text":text_report,"json":json_text,"html":html_report}[args.format](result)
            if args.format == "json" and len(content.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
                raise IngError("Plan exceeds 64 MiB; split the project")
            emit(content,args.out,args.portable_output)
            if args.exit_zero:
                return 0
            return 4 if result["counts"]["review"] else 3 if result["counts"]["redo"] or result["removed_tasks"] else 0
    except BrokenPipeError:
        return 2
    except (IngError, OSError, ValueError, RecursionError) as exc:
        print(f"ing: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
