"""Strict portable ING 1 document validation and deterministic graph ordering."""
from __future__ import annotations

import hashlib
import heapq
import json
import re
import unicodedata
from difflib import get_close_matches
from pathlib import Path, PurePosixPath
from typing import Any

MAX_DOCUMENT_BYTES = 4 * 1024 * 1024
MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024
MAX_ARTIFACT_BYTES = 32 * 1024 * 1024
MAX_ITEMS = 5000
MAX_EDGES = 100_000
MAX_TASK_ERRORS = 20
MAX_INT = (1 << 53) - 1
ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,79}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
RESERVED = {"con", "prn", "aux", "nul", "conin$", "conout$", *(f"{prefix}{digit}" for prefix in ("com", "lpt") for digit in "123456789¹²³")}


class IngError(ValueError):
    """An invalid or unsupported document/operation."""


def _duplicate_free(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise IngError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _int(s: str) -> int:
    # Bound before conversion to avoid excessively large integer parsing.
    if len(s) > 17:
        raise IngError("Integer outside portable IEEE-754 safe range")
    n = int(s)
    if abs(n) > MAX_INT:
        raise IngError("Integer outside portable IEEE-754 safe range")
    return n


def _not_number(_: str) -> Any:
    raise IngError("Floating point values and non-finite numbers are not permitted")


def _scalars(v: Any, depth: int = 0) -> None:
    if depth > 40:
        raise IngError("JSON nesting exceeds 40")
    if isinstance(v, str):
        try:
            v.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise IngError("Invalid Unicode scalar") from exc
    elif type(v) is int:
        if abs(v) > MAX_INT:
            raise IngError("Integer outside portable range")
    elif v is None or type(v) is bool:
        return
    elif isinstance(v, list):
        for x in v:
            _scalars(x, depth + 1)
    elif isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                raise IngError("Object keys must be strings")
            _scalars(k, depth + 1)
            _scalars(x, depth + 1)
    else:
        raise IngError("Only JSON scalars, arrays and objects are permitted")


def loads(raw: bytes, limit: int = MAX_DOCUMENT_BYTES) -> Any:
    if len(raw) > limit:
        raise IngError(f"Document exceeds {limit // (1024 * 1024)} MiB")
    try:
        value = json.loads(raw.decode("utf-8", errors="strict"),
                           object_pairs_hook=_duplicate_free, parse_int=_int,
                           parse_float=_not_number, parse_constant=_not_number)
        _scalars(value)
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise IngError(f"Invalid UTF-8 JSON: {exc}") from exc


def load(path: str | Path, limit: int = MAX_DOCUMENT_BYTES) -> Any:
    try:
        with Path(path).open("rb") as f:
            return loads(f.read(limit + 1), limit)
    except OSError as exc:
        raise IngError(f"Cannot read document {Path(path).name}: {exc.strerror}") from exc


def canonical(value: Any) -> bytes:
    _scalars(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def obj(x: Any, required: set[str], optional: set[str], context: str) -> dict:
    if type(x) is not dict:
        raise IngError(f"{context} must be an object")
    missing = required - x.keys()
    unknown = x.keys() - (required | optional)
    if missing or unknown:
        raise IngError(f"{context}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    return x


def string(x: Any, name: str, maxsize: int = 4096) -> str:
    if not isinstance(x, str) or not x.strip() or len(x) > maxsize or "\0" in x:
        raise IngError(f"{name}: expected non-empty text of at most {maxsize} characters")
    return x


def ident(x: Any, name: str) -> str:
    if not isinstance(x, str) or not ID.fullmatch(x):
        raise IngError(f"{name}: invalid identifier")
    return x


def path(x: Any, name: str) -> str:
    s = string(x, name, 512)
    if unicodedata.normalize("NFC", s) != s:
        raise IngError(f"{name}: path must use NFC Unicode normalization")
    parts = s.split("/")
    if any(p in {"", ".", ".."} or p[-1:] in {".", " "} or
           any(ord(ch) < 32 or ch in '\\:<>|"*?' for ch in p) or
           p.split(".")[0].rstrip(" ").casefold() in RESERVED or
           len(p.encode("utf-8")) > 255 or len(p.encode("utf-16-le")) // 2 > 255 for p in parts):
        raise IngError(f"{name}: expected safe relative POSIX file path")
    if PurePosixPath(s).is_absolute():
        raise IngError(f"{name}: absolute paths are forbidden")
    return s


def array(v: Any, name: str, maxsize: int = MAX_ITEMS) -> list:
    if type(v) is not list or len(v) > maxsize:
        raise IngError(f"{name}: expected array with at most {maxsize} elements")
    return v


def integer(x: Any, name: str, lower: int = 0, upper: int = MAX_INT) -> int:
    if type(x) is not int or not lower <= x <= upper:
        raise IngError(f"{name}: expected integer in {lower}..{upper}")
    return x


def refs(v: Any, name: str) -> list[str]:
    items = [ident(x, name) for x in array(v, name)]
    if len(set(items)) != len(items):
        raise IngError(f"{name}: duplicate reference")
    return sorted(items)


def check(c: Any) -> dict:
    if type(c) is not dict:
        raise IngError("check must be an object")
    k = c.get("kind")
    if k == "nonempty":
        obj(c, {"kind"}, set(), "nonempty check")
    elif k == "byte_size":
        obj(c, {"kind", "min", "max"}, set(), "byte_size check")
        integer(c["min"], "min", 0, MAX_ARTIFACT_BYTES)
        integer(c["max"], "max", c["min"], MAX_ARTIFACT_BYTES)
    elif k == "text_contains":
        obj(c, {"kind", "text"}, set(), "text_contains check")
        string(c["text"], "check.text", 1024)
    elif k == "json_equals":
        obj(c, {"kind", "pointer", "value"}, set(), "json_equals check")
        pointer = c["pointer"]
        if not isinstance(pointer, str) or len(pointer) > 512 or (pointer and not pointer.startswith("/")) or re.search(r"~(?![01])", pointer):
            raise IngError("check.pointer: invalid JSON Pointer")
        _scalars(c["value"])
        if type(c["value"]) not in (str, int, bool, type(None)):
            raise IngError("check.value: expected JSON scalar")
    elif k == "csv_rows":
        obj(c, {"kind", "min", "max"}, set(), "csv_rows check")
        integer(c["min"], "min", 0, 1_000_000)
        integer(c["max"], "max", c["min"], 1_000_000)
    elif k == "csv_sum":
        obj(c, {"kind", "column", "equals"}, set(), "csv_sum check")
        string(c["column"], "check.column", 128)
        integer(c["equals"], "check.equals", -MAX_INT)
    else:
        raise IngError(f"Unsupported check kind: {k!r}")
    return dict(c)


def _unique(items: list[dict], name: str) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for item in items:
        key = item["id"]
        if key in result:
            raise IngError(f"{name}: duplicate ID {key!r}")
        result[key] = item
    return result


def _unknown(task: str, kind: str, key: str, known: dict[str, dict]) -> IngError:
    message = f"{task}: unknown {kind} {key}"
    matches = get_close_matches(key, known, n=1, cutoff=0.75)
    if matches:
        message += f". Did you mean {matches[0]}?"
    return IngError(message)


def order(tasks: list[dict]) -> list[str]:
    """Kahn ordering, with lexical tie breaks, no recursion."""
    by = _unique(tasks, "tasks")
    followers: dict[str, list[str]] = {k: [] for k in by}
    degree = {k: len(t["depends_on"]) for k, t in by.items()}
    for k, t in by.items():
        for dep in t["depends_on"]:
            if dep not in by:
                raise _unknown(k, "task prerequisite", dep, by)
            followers[dep].append(k)
    queue = [k for k, d in degree.items() if not d]
    heapq.heapify(queue)
    result: list[str] = []
    while queue:
        k = heapq.heappop(queue)
        result.append(k)
        for follower in followers[k]:
            degree[follower] -= 1
            if degree[follower] == 0:
                heapq.heappush(queue, follower)
    if len(result) != len(by):
        raise IngError("Task dependency graph contains a cycle")
    return result


def _note(item: dict, kind: str) -> dict:
    if "note" not in item:
        return {}
    return {"note": string(item["note"], f"{kind}.note")}


def validate(document: Any) -> dict:
    _scalars(document)
    obj(document, {"format", "project", "requirements", "sources", "tasks"}, {"title"}, "manifest")
    if document["format"] != "ing/1":
        raise IngError("Unsupported manifest format; expected ing/1")
    project = ident(document["project"], "project")
    title = string(document.get("title", project), "title", 256)
    requirements = []
    for v in array(document["requirements"], "requirements"):
        obj(v, {"id", "text"}, {"note"}, "requirement")
        requirements.append({"id": ident(v["id"], "requirement.id"),
                             "text": string(v["text"], "requirement.text", 8192),
                             **_note(v, "requirement")})
    sources = []
    for v in array(document["sources"], "sources"):
        obj(v, {"id", "path"}, {"note"}, "source")
        sources.append({"id": ident(v["id"], "source.id"), "path": path(v["path"], "source.path"),
                        **_note(v, "source")})
    tasks = []
    edges = 0
    for v in array(document["tasks"], "tasks"):
        obj(v, {"id","requirements","sources","depends_on","artifact","checks"}, {"title","note"}, "task")
        k = ident(v["id"], "task.id")
        item = {
            "id": k, "title": string(v.get("title", k), "task.title", 256),
            **_note(v, "task"),
            "requirements": refs(v["requirements"], f"{k}.requirements"),
            "sources": refs(v["sources"], f"{k}.sources"),
            "depends_on": refs(v["depends_on"], f"{k}.depends_on"),
            "artifact": path(v["artifact"], f"{k}.artifact"),
            "checks": [check(c) for c in array(v["checks"], f"{k}.checks", 50)],
        }
        edges += len(item["requirements"]) + len(item["sources"]) + len(item["depends_on"])
        if edges > MAX_EDGES:
            raise IngError("Manifest exceeds 100,000 dependency edges")
        tasks.append(item)
    if not tasks:
        raise IngError("Manifest must define at least one task")
    req_by, src_by, task_by = _unique(requirements, "requirements"), _unique(sources, "sources"), _unique(tasks, "tasks")
    # One source/one artifact per portable path, including case-insensitive collisions.
    claimed: dict[str, str] = {}
    for key, p in [(f"source {x['id']}", x["path"]) for x in sources] + [(f"task {x['id']}", x["artifact"]) for x in tasks]:
        folded = p.casefold()
        if folded in claimed:
            raise IngError(f"File path collision between {key} and {claimed[folded]}")
        claimed[folded] = key
    for p in sorted(claimed):
        prefix = p
        while "/" in prefix:
            prefix = prefix.rsplit("/",1)[0]
            if prefix in claimed:
                raise IngError(f"File/directory path collision between {claimed[p]} and {claimed[prefix]}")
    # Collect independent errors before attempting a topological sort.
    errors = []
    references = (("requirements", "requirement", req_by),
                  ("sources", "source", src_by),
                  ("depends_on", "task prerequisite", task_by))

    def report(message: str) -> None:
        errors.append(message)
        if len(errors) == MAX_TASK_ERRORS:
            raise IngError("\n".join(errors))

    for task_id in sorted(task_by):
        task = task_by[task_id]
        if not task["checks"]:
            report(f"{task_id}: at least one explicit artifact check is required")
        if not any(task[field] for field, _, _ in references):
            report(f"{task_id}: declare at least one dependency")
        for field, kind, known in references:
            for key in task[field]:
                if key not in known:
                    report(str(_unknown(task_id, kind, key, known)))
    if errors:
        raise IngError("\n".join(errors))
    order(tasks)
    return {"format":"ing/1", "project":project, "title":title,
            "requirements":[req_by[k] for k in sorted(req_by)],
            "sources":[src_by[k] for k in sorted(src_by)],
            "tasks":[task_by[k] for k in sorted(task_by)]}


def by_id(items: list[dict]) -> dict[str, dict]:
    return {x["id"]: x for x in items}
