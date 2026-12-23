"""Data-only operations shared by the guided desktop interface.

The frontend passes explicitly selected paths. No command execution, external
connections, inferred rules, background scans or artifact updates.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from .model import IngError, MAX_SNAPSHOT_BYTES, load, validate
from .engine import capture, plan
from .report import html_report

def calculate(action: str, manifest: str, root: str | None = None, baseline: str | None = None) -> dict:
    if not manifest:
        raise IngError("Choose a .ing manifest first.")
    project = validate(load(manifest))
    location = Path(root) if root else Path(manifest).absolute().parent
    if action == "validate":
        return {"kind": "validation", "data": project, "message": f"Valid manifest · {len(project['tasks'])} tasks"}
    if action == "capture":
        result = capture(project, location)
        verified = sum(x["status"] == "verified" for x in result["tasks"].values())
        return {"kind":"snapshot", "data":result,
                "message":f"{verified} of {len(result['tasks'])} tasks verified. Review unverified evidence before reuse."}
    if action == "compare":
        if not baseline:
            raise IngError("Choose a saved baseline before comparing.")
        result = plan(load(baseline, MAX_SNAPSHOT_BYTES), project, location)
        c = result["counts"]
        return {"kind":"plan","data":result,
                "message":f"{c['reuse']} reuse  ·  {c['redo']} redo  ·  {c['review']} review  ·  {len(result['removed_tasks'])} removed"}
    raise IngError("Unknown workspace operation")

def rows(result: dict) -> list[tuple[str, str, str]]:
    data = result["data"]
    if result["kind"] == "validation":
        return [(t["id"],"Defined",t["artifact"]) for t in data["tasks"]]
    if result["kind"] == "snapshot":
        return [(k,"Verified" if e["status"]=="verified" else "Review",
                 "All declared checks pass" if e["status"]=="verified" else "Missing or unverified evidence")
                for k,e in data["tasks"].items()]
    return [(t["id"],t["status"].capitalize(),"; ".join(t["reasons"]).replace("_"," "))
            for t in data["tasks"]] + [(k,"Removed","No files were deleted") for k in data["removed_tasks"]]

def serialize_result(result: dict, fmt: str) -> str:
    kind = result["kind"]
    if fmt == "html" and kind == "plan":
        return html_report(result["data"])
    if fmt == "json" and kind in {"snapshot", "plan"}:
        text = json.dumps(result["data"], ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
        if len(text.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
            raise IngError("Result exceeds the portable document size limit; split the project.")
        return text
    raise IngError("This result cannot be exported in the selected format.")
