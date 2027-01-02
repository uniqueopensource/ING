"""Local, read-only artifact evidence and change-impact analysis.

ING does not execute tasks, connect to services, or infer semantic equivalence.
Captures are user-trusted baselines, not proof of authorship or provenance.
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .model import (HEX, MAX_ARTIFACT_BYTES, MAX_INT, IngError, by_id, digest,
                    loads, obj, order, string, validate)


@dataclass(frozen=True)
class Observation:
    status: str
    digest: str | None = None
    size: int | None = None
    reason: str | None = None

    def as_dict(self) -> dict:
        return {"status": self.status, "sha256": self.digest,
                "bytes": self.size, "reason": self.reason}


class LocalWorkspace:
    """Read only named regular files under an explicit, trusted root."""
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise IngError("Workspace root is not a directory")

    def observe(self, relative: str) -> tuple[Observation, bytes | None]:
        # All callers pass a path from a validated manifest. Revalidate for
        # direct library users and refuse symlinks at every existing component.
        from .model import path
        relative = path(relative, "workspace path")
        candidate = self.root
        try:
            for component in relative.split("/"):
                candidate = candidate / component
                entry = candidate.lstat()
                if stat.S_ISLNK(entry.st_mode):
                    return Observation("unavailable", reason="symlink"), None
                # Do not traverse Windows junctions or other reparse points.
                if getattr(entry, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
                    return Observation("unavailable", reason="symlink"), None
            candidate.resolve(strict=True).relative_to(self.root)
            initial = candidate.stat()
            if not stat.S_ISREG(initial.st_mode):
                return Observation("unavailable", reason="not_regular_file"), None
            if initial.st_size > MAX_ARTIFACT_BYTES:
                return Observation("unavailable", reason="file_size_limit"), None
            # O_NOFOLLOW when supported; O_NONBLOCK protects against a FIFO
            # substitution after lstat. The trusted root must not be writable
            # by untrusted processes during observation.
            flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            fd = os.open(candidate, flags)
            with os.fdopen(fd, "rb") as f:
                before = os.fstat(f.fileno())
                if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_ARTIFACT_BYTES:
                    return Observation("unavailable", reason="file_not_supported"), None
                if (initial.st_ino, initial.st_dev) != (before.st_ino, before.st_dev):
                    return Observation("unavailable", reason="changed_while_opening"), None
                data = f.read(MAX_ARTIFACT_BYTES + 1)
                after = os.fstat(f.fileno())
            if len(data) > MAX_ARTIFACT_BYTES:
                return Observation("unavailable", reason="file_size_limit"), None
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns) or len(data) != after.st_size:
                return Observation("unavailable", reason="changed_while_reading"), None
            return Observation("available", hashlib.sha256(data).hexdigest(), len(data)), data
        except FileNotFoundError:
            return Observation("unavailable", reason="missing"), None
        except PermissionError:
            return Observation("unavailable", reason="permission_denied"), None
        except ValueError:
            return Observation("unavailable", reason="outside_workspace"), None
        except OSError:
            return Observation("unavailable", reason="read_error"), None


def _json_pointer(data: Any, pointer: str) -> tuple[bool, Any]:
    if not pointer:
        return True, data
    current = data
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if type(current) is dict and token in current:
            current = current[token]
        elif type(current) is list and token.isascii() and token.isdigit() and len(token) < 12 and (token == "0" or not token.startswith("0")):
            i = int(token)
            if i >= len(current):
                return False, None
            current = current[i]
        else:
            return False, None
    return True, current


def _csv(data: bytes) -> tuple[list[str], list[list[str]]]:
    text = data.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    hdr = next(reader, None)
    if not hdr or any(not x for x in hdr) or len(hdr) != len(set(hdr)):
        raise ValueError("Invalid CSV header")
    rows = []
    for row in reader:
        if len(row) != len(hdr):
            raise ValueError("Inconsistent CSV row width")
        rows.append(row)
        if len(rows) > 1_000_000:
            raise ValueError("CSV row limit exceeded")
    return hdr, rows


def _checked_int(value: str) -> int:
    if len(value) > 17 or not value or not value.isascii():
        raise ValueError("Expected bounded integer")
    s = value[1:] if value[0] == "-" else value
    if not s.isdigit():
        raise ValueError("Expected decimal integer")
    i = int(value)
    if abs(i) > MAX_INT:
        raise ValueError("Integer out of range")
    return i


def evaluate(data: bytes, rules: list[dict]) -> list[dict]:
    """Evaluate explicit data-only predicates, never dynamic code."""
    result = []
    parsed_json = None
    parsed_csv = None
    csv_loaded = json_loaded = False
    for i, rule in enumerate(rules):
        kind = rule["kind"]
        passed = False
        reason = "predicate_false"
        try:
            if kind == "nonempty":
                passed = bool(data)
            elif kind == "byte_size":
                passed = rule["min"] <= len(data) <= rule["max"]
            elif kind == "text_contains":
                passed = rule["text"] in data.decode("utf-8")
            elif kind == "json_equals":
                if not json_loaded:
                    parsed_json = loads(data)
                    json_loaded = True
                found, value = _json_pointer(parsed_json, rule["pointer"])
                expected = rule["value"]
                passed = found and type(value) is type(expected) and value == expected
            elif kind in {"csv_rows", "csv_sum"}:
                if not csv_loaded:
                    parsed_csv = _csv(data)
                    csv_loaded = True
                assert parsed_csv is not None
                header, rows = parsed_csv
                if kind == "csv_rows":
                    passed = rule["min"] <= len(rows) <= rule["max"]
                else:
                    idx = header.index(rule["column"])
                    total = 0
                    for row in rows:
                        total += _checked_int(row[idx])
                        if abs(total) > MAX_INT:
                            raise ValueError("Sum exceeds portable integer range")
                    passed = total == rule["equals"]
            else:
                raise IngError("Unsupported rule")
        except (ValueError, UnicodeError, csv.Error, RecursionError):
            reason = "artifact_format_or_value_invalid"
        result.append({"index":i,"kind":kind,"passed":passed,"reason":None if passed else reason})
    return result


def _sources(m: dict, w: LocalWorkspace) -> dict[str, dict]:
    return {s["id"]: w.observe(s["path"])[0].as_dict() for s in m["sources"]}


def _observe_task(node: dict, w: LocalWorkspace) -> dict:
    obs, data = w.observe(node["artifact"])
    checks = evaluate(data, node["checks"]) if data is not None else []
    return {"artifact":obs.as_dict(),"checks":checks}


def capture(manifest: Any, root: str | Path, label: str | None = None) -> dict:
    """Capture explicitly declared artifacts after an operator-produced run."""
    m = validate(manifest)
    w = LocalWorkspace(root)
    sources = _sources(m, w)
    tasks = by_id(m["tasks"])
    observations: dict[str, dict] = {}
    for k in order(m["tasks"]):
        t = tasks[k]
        evidence = _observe_task(t, w)
        own = evidence["artifact"]["status"] == "available" and all(c["passed"] for c in evidence["checks"])
        upstream = all(observations[d]["status"] == "verified" for d in t["depends_on"])
        source_ready = all(sources[s]["status"] == "available" for s in t["sources"])
        evidence["status"] = "verified" if own and upstream and source_ready else "unverified"
        observations[k] = evidence
    body: dict[str, Any] = {"format":"ing-snapshot/1", "manifest":m, "manifest_sha256":digest(m),
                            "sources":sources,"tasks":observations}
    if label is not None:
        body["label"] = string(label, "snapshot.label", 256)
    return {**body, "snapshot_sha256":digest(body)}


def _verify_observation(o: Any, label: str) -> None:
    obj(o, {"status","sha256","bytes","reason"}, set(), label)
    if o["status"] == "available":
        if not isinstance(o["sha256"], str) or not HEX.fullmatch(o["sha256"]) or type(o["bytes"]) is not int or not 0 <= o["bytes"] <= MAX_ARTIFACT_BYTES or o["reason"] is not None:
            raise IngError(f"{label}: malformed available observation")
    elif o["status"] == "unavailable":
        if o["sha256"] is not None or o["bytes"] is not None or not isinstance(o["reason"], str) or not o["reason"]:
            raise IngError(f"{label}: malformed unavailable observation")
    else:
        raise IngError(f"{label}: unknown observation status")


def verify_snapshot(snapshot: Any) -> dict:
    # Canonicalization also validates scalar types and bounds before inspecting
    # potentially malformed caller-supplied Python objects.
    from .model import canonical
    canonical(snapshot)
    obj(snapshot, {"format","manifest","manifest_sha256","sources","tasks","snapshot_sha256"}, {"label"}, "snapshot")
    if "label" in snapshot:
        string(snapshot["label"], "snapshot.label", 256)
    if snapshot["format"] != "ing-snapshot/1":
        raise IngError("Unsupported snapshot format")
    if digest({k:v for k,v in snapshot.items() if k != "snapshot_sha256"}) != snapshot["snapshot_sha256"]:
        raise IngError("Snapshot integrity checksum mismatch")
    m = validate(snapshot["manifest"])
    if m != snapshot["manifest"] or digest(m) != snapshot["manifest_sha256"]:
        raise IngError("Snapshot manifest is not canonical or checksum mismatches")
    tasks, sources = by_id(m["tasks"]), by_id(m["sources"])
    obj(snapshot["sources"], set(sources), set(), "snapshot.sources")
    obj(snapshot["tasks"], set(tasks), set(), "snapshot.tasks")
    for k, o in snapshot["sources"].items():
        _verify_observation(o, f"source {k}")
    for k in order(m["tasks"]):
        e = snapshot["tasks"][k]
        t = tasks[k]
        obj(e, {"artifact","checks","status"}, set(), f"evidence {k}")
        _verify_observation(e["artifact"], f"artifact {k}")
        if type(e["checks"]) is not list:
            raise IngError(f"evidence {k}: checks must be an array")
        expected = t["checks"] if e["artifact"]["status"] == "available" else []
        if len(e["checks"]) != len(expected):
            raise IngError(f"evidence {k}: check count mismatch")
        for i, c in enumerate(e["checks"]):
            obj(c, {"index","kind","passed","reason"}, set(), "check evidence")
            if type(c["index"]) is not int or c["index"] != i or c["kind"] != expected[i]["kind"] or type(c["passed"]) is not bool:
                raise IngError(f"evidence {k}: malformed check evidence")
            if c["passed"] and c["reason"] is not None or not c["passed"] and c["reason"] not in {"predicate_false","artifact_format_or_value_invalid"}:
                raise IngError(f"evidence {k}: invalid check reason")
        own = e["artifact"]["status"] == "available" and all(c["passed"] for c in e["checks"])
        upstream = all(snapshot["tasks"][d]["status"] == "verified" for d in t["depends_on"])
        src = all(snapshot["sources"][s]["status"] == "available" for s in t["sources"])
        expected_status = "verified" if own and upstream and src else "unverified"
        if e["status"] != expected_status:
            raise IngError(f"evidence {k}: inconsistent verification status")
    return snapshot


def _operational(item: dict) -> dict:
    return {k:v for k,v in item.items() if k not in ("title", "note")}


def plan(snapshot: Any, desired: Any, root: str | Path) -> dict:
    """Classify tasks; do not perform actions. Unknown evidence never permits reuse."""
    old = verify_snapshot(snapshot)
    m = validate(desired)
    om = old["manifest"]
    if m["project"] != om["project"]:
        raise IngError("Cannot plan reuse across different project IDs")
    w = LocalWorkspace(root)
    tasks, old_tasks = by_id(m["tasks"]), by_id(om["tasks"])
    req, old_req = by_id(m["requirements"]), by_id(om["requirements"])
    src, old_src = by_id(m["sources"]), by_id(om["sources"])
    current_src = _sources(m, w)
    rows: dict[str, dict] = {}
    for k in order(m["tasks"]):
        t = tasks[k]
        p = old_tasks.get(k)
        redo: list[str] = []
        review: list[str] = []
        if p is None:
            redo.append("new_task")
        elif _operational(p) != _operational(t):
            redo.append("task_definition_changed")
        changes: list[dict] = []
        for r in t["requirements"]:
            if r not in old_req or _operational(req[r]) != _operational(old_req[r]):
                redo.append(f"requirement_changed:{r}")
                changes.append({"id":r,"before":old_req.get(r,{}).get("text"),
                                "after":req[r]["text"]})
        for s in t["sources"]:
            cur = current_src[s]
            prev = old["sources"].get(s)
            if cur["status"] != "available":
                review.append(f"source_unavailable:{s}:{cur['reason']}")
            elif prev is None or _operational(src[s]) != _operational(old_src[s]):
                redo.append(f"source_definition_changed:{s}")
            elif prev["status"] != "available":
                review.append(f"baseline_source_unverified:{s}")
            elif cur["sha256"] != prev["sha256"]:
                redo.append(f"source_content_changed:{s}")
        for d in t["depends_on"]:
            if rows[d]["status"] == "review":
                review.append(f"upstream_review:{d}")
            elif rows[d]["status"] == "redo":
                redo.append(f"upstream_redo:{d}")
        evidence = _observe_task(t, w)
        artifact = evidence["artifact"]
        previous = old["tasks"].get(k)
        if previous is not None:
            if previous["status"] != "verified":
                review.append("baseline_task_unverified")
            if artifact["status"] == "unavailable":
                if artifact["reason"] == "missing":
                    redo.append("artifact_missing")
                else:
                    review.append(f"artifact_unavailable:{artifact['reason']}")
            else:
                if previous["artifact"]["status"] != "available":
                    review.append("baseline_artifact_unverified")
                elif artifact["sha256"] != previous["artifact"]["sha256"]:
                    redo.append("artifact_content_changed")
                if any(not c["passed"] for c in evidence["checks"]):
                    redo.append("artifact_check_failed")
        # New work may not have an output yet, but inaccessible existing
        # outputs or unresolved input dependencies must remain review.
        elif artifact["status"] == "unavailable" and artifact["reason"] != "missing":
            review.append(f"artifact_unavailable:{artifact['reason']}")
        status = "review" if review else "redo" if redo else "reuse"
        reasons = list(dict.fromkeys(review + redo)) or ["unchanged_dependencies_and_verified_artifact"]
        rows[k] = {"id":k,"title":t["title"],"artifact":t["artifact"],"depends_on":t["depends_on"],
                   "status":status,"reasons":reasons,"requirement_changes":changes,
                   "current_evidence":evidence}
    result_rows = list(rows.values())
    count = {status:sum(r["status"] == status for r in result_rows) for status in ("reuse","redo","review")}
    removed = sorted(set(old_tasks) - set(tasks))
    body = {"format":"ing-plan/1","project":m["project"],"title":m["title"],
            "baseline_sha256":old["snapshot_sha256"],"desired_sha256":digest(m),
            "counts":count,"removed_tasks":removed,"sources":current_src,"tasks":result_rows}
    if "label" in old:
        body["baseline_label"] = old["label"]
    # Store shared notes once, even when many tasks reference the same input.
    notes = [{"kind":kind, "id":item["id"], "text":item["note"]}
             for kind in ("requirement", "source", "task")
             for item in m[kind + "s"] if "note" in item]
    if notes:
        body["notes"] = notes
    return {**body,"plan_sha256":digest(body)}

def check_plan(saved: Any, snapshot: Any, desired: Any, root: str | Path) -> dict:
    """Recompute a saved plan against current local evidence. Never execute tasks.

    A match confirms reproducibility of this report, not authorization, authenticity,
    completeness of dependencies, or correctness of the requirements themselves.
    """
    from .model import canonical
    actual = plan(snapshot, desired, root)
    if canonical(saved) != canonical(actual):
        return {"status": "different", "current_plan_sha256": actual["plan_sha256"],
                "counts": actual["counts"], "note": "Recompute and review the plan."}
    return {"status": "matches_current_evidence", "current_plan_sha256": actual["plan_sha256"],
            "counts": actual["counts"], "note": "Match does not imply authorization or that every task is reusable."}
