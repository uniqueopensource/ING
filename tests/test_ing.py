from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ing import IngError, capture, check_plan, plan, validate, verify_snapshot
from ing.engine import MAX_ARTIFACT_BYTES, LocalWorkspace, evaluate
from ing.model import canonical, check, digest, loads, order
from ing.report import html_report, text_report


def manifest():
    return {
        "format": "ing/1", "project": "sales", "title": "Sales report",
        "requirements": [{"id":"r1","text":"Validate raw data"},{"id":"r2","text":"Sum all orders"}],
        "sources": [{"id":"raw","path":"raw.csv"}],
        "tasks": [
            {"id":"clean","requirements":["r1"],"sources":["raw"],"depends_on":[],"artifact":"clean.csv",
             "checks":[{"kind":"csv_rows","min":2,"max":2}]},
            {"id":"total","requirements":["r2"],"sources":[],"depends_on":["clean"],"artifact":"total.json",
             "checks":[{"kind":"json_equals","pointer":"/total","value":30}]},
            {"id":"summary","requirements":[],"sources":[],"depends_on":["total"],"artifact":"summary.txt",
             "checks":[{"kind":"text_contains","text":"30"}]},
            {"id":"other","requirements":["r1"],"sources":[],"depends_on":[],"artifact":"other.txt",
             "checks":[{"kind":"nonempty"}]}
        ]}


class ModelTests(unittest.TestCase):
    def test_invalid_references_reported_together(self):
        m = manifest()
        m["tasks"][0].update(requirements=["missing"], sources=["absent"])
        m["tasks"][1]["depends_on"] = ["gone"]
        expected = ["clean: unknown requirement missing", "clean: unknown source absent",
                    "total: unknown task prerequisite gone"]
        for _ in range(2):
            with self.assertRaises(IngError) as caught:
                validate(m)
            self.assertEqual(str(caught.exception).splitlines(), expected)
            m["tasks"].reverse()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.ing"
            path.write_text(json.dumps(m), encoding="utf-8")
            result = subprocess.run([sys.executable, "-m", "ing", "validate", str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            for message in expected:
                self.assertIn(message, result.stderr)

    def test_missing_checks_and_dependencies(self):
        m = manifest()
        m["tasks"][0]["checks"] = []
        m["tasks"][3]["requirements"] = []
        with self.assertRaises(IngError) as caught:
            validate(m)
        self.assertIn("clean: at least one explicit artifact check", str(caught.exception))
        self.assertIn("other: declare at least one dependency", str(caught.exception))

    def test_reference_error_limit(self):
        m = manifest()
        m["tasks"][0]["sources"] = [f"missing{i}" for i in range(30)]
        with self.assertRaises(IngError) as caught:
            validate(m)
        self.assertEqual(len(str(caught.exception).splitlines()), 20)

    def test_invalid_notes(self):
        for group in ("requirements", "sources", "tasks"):
            for value in (None, 42, "  ", "x" * 4097, "a\0b"):
                m = manifest()
                m[group][0]["note"] = value
                with self.subTest(group=group, value=type(value)), self.assertRaises(IngError):
                    validate(m)

    def test_suggests_only_close_ids_of_the_right_kind(self):
        for field, typo, match in [
            ("requirements", "activ_only", "active_only"),
            ("sources", "raww", "raw"),
            ("depends_on", "totl", "total"),
        ]:
            with self.subTest(field=field):
                m = manifest()
                m["requirements"].append({"id": "active_only", "text": "Active orders"})
                m["tasks"][2][field] = [typo]
                with self.assertRaises(IngError) as error:
                    validate(m)
                self.assertTrue(str(error.exception).endswith(f"Did you mean {match}?"))
                m["tasks"][2][field] = ["unrelated_identifier"]
                with self.assertRaises(IngError) as error:
                    validate(m)
                self.assertNotIn("Did you mean", str(error.exception))

    def test_suggests_only_one_id_when_several_are_close(self):
        m = manifest()
        m["requirements"] += [{"id": f"report{i}", "text": "Report"} for i in range(5)]
        m["tasks"][0]["requirements"] = ["report"]
        with self.assertRaisesRegex(IngError, r"unknown requirement report\. Did you mean report[0-4]\?$"):
            validate(m)

    def test_portable_reserved_names_and_long_file_component(self):
        for path in ("conin$.txt","LPT².txt","con .txt","x"*256+".csv","名"*100+".txt"):
            m=manifest()
            m["tasks"][0]["artifact"]=path
            with self.subTest(path=path),self.assertRaises(IngError): validate(m)

    def test_manifest_normalizes(self):
        m=manifest(); n=validate(m)
        self.assertEqual(n,validate(n))
        self.assertEqual(order(n["tasks"]),["clean","other","total","summary"])

    def test_order_deterministic_under_shuffle(self):
        a=manifest(); b=copy.deepcopy(a); b["tasks"].reverse(); b["requirements"].reverse()
        self.assertEqual(digest(validate(a)),digest(validate(b)))

    def test_duplicate_json_keys(self):
        with self.assertRaises(IngError): loads(b'{"a":1,"a":2}')

    def test_invalid_utf8(self):
        with self.assertRaises(IngError): loads(b'{"a":"\xff"}')

    def test_invalid_unicode_escape(self):
        with self.assertRaises(IngError): loads(b'{"a":"\\ud800"}')

    def test_floats_and_nonfinite(self):
        for n in [b'1.2',b'1e3',b'NaN',b'Infinity',b'-Infinity']:
            with self.subTest(n=n),self.assertRaises(IngError): loads(n)

    def test_oversized_integer(self):
        with self.assertRaises(IngError): loads(b'9007199254740992')

    def test_json_size_limit(self):
        with self.assertRaises(IngError): loads(b' '*100,limit=50)

    def test_unknown_field(self):
        m=manifest();m["danger"]="do something"
        with self.assertRaises(IngError): validate(m)

    def test_wrong_format(self):
        m=manifest();m["format"]="ing/2"
        with self.assertRaises(IngError): validate(m)

    def test_duplicate_id(self):
        m=manifest();m["tasks"].append(copy.deepcopy(m["tasks"][0]))
        with self.assertRaises(IngError): validate(m)

    def test_duplicate_reference(self):
        m=manifest();m["tasks"][0]["requirements"]=["r1","r1"]
        with self.assertRaises(IngError): validate(m)

    def test_unresolved_requirement(self):
        m=manifest();m["tasks"][0]["requirements"]=["missing"]
        with self.assertRaises(IngError): validate(m)

    def test_unresolved_source(self):
        m=manifest();m["tasks"][0]["sources"]=["missing"]
        with self.assertRaises(IngError): validate(m)

    def test_unresolved_task(self):
        m=manifest();m["tasks"][0]["depends_on"]=["missing"]
        with self.assertRaises(IngError): validate(m)

    def test_cycle(self):
        m=manifest();m["tasks"][0]["depends_on"]=["summary"]
        with self.assertRaisesRegex(IngError,"cycle"): validate(m)

    def test_self_cycle(self):
        m=manifest();m["tasks"][0]["depends_on"]=["clean"]
        with self.assertRaisesRegex(IngError,"cycle"): validate(m)

    def test_reject_absolute_traversal_reserved_paths(self):
        for path in ["/etc/passwd","../outside","a/../b","a//b","C:/data","a\\b","nul","a/COM1.txt","file. ","a:secret","x\0y"]:
            m=manifest();m["tasks"][0]["artifact"]=path
            with self.subTest(path=path),self.assertRaises(IngError): validate(m)

    def test_file_directory_collision(self):
        m=manifest();m["tasks"][0]["artifact"]="raw.csv/child"
        with self.assertRaises(IngError): validate(m)

    def test_non_normalized_path_rejected(self):
        m=manifest();m["tasks"][0]["artifact"]="e\u0301.txt"
        with self.assertRaisesRegex(IngError,"NFC"): validate(m)

    def test_collision(self):
        m=manifest();m["tasks"][0]["artifact"]="RAW.CSV"
        with self.assertRaises(IngError): validate(m)

    def test_checks_required(self):
        m=manifest();m["tasks"][0]["checks"]=[]
        with self.assertRaises(IngError): validate(m)

    def test_unknown_check_rejected(self):
        m=manifest();m["tasks"][0]["checks"]=[{"kind":"execute","command":"anything"}]
        with self.assertRaises(IngError): validate(m)

    def test_output_without_declared_dependencies_rejected(self):
        m=manifest();m["tasks"][0]["requirements"]=[];m["tasks"][0]["sources"]=[]
        with self.assertRaises(IngError): validate(m)

    def test_json_pointer_validation(self):
        m=manifest();m["tasks"][1]["checks"][0]["pointer"]="/invalid~2"
        with self.assertRaises(IngError): validate(m)

    def test_canonical_bytes(self):
        self.assertEqual(canonical({"z":1,"a":"é"}), '{"a":"é","z":1}'.encode())
        self.assertEqual(len(digest({"a":True})),64)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        for p, s in {"raw.csv":"id,amount\n1,10\n2,20\n","clean.csv":"id,amount\n1,10\n2,20\n",
                     "total.json":'{"total":30}',"summary.txt":"Total = 30","other.txt":"Data validated"}.items():
            (self.root/p).write_text(s,encoding="utf-8")
        self.manifest=manifest()

    def tearDown(self):
        self.temp.cleanup()

    def statuses(self, p):
        return {t["id"]:t["status"] for t in p["tasks"]}

    def test_capture_verified(self):
        s=capture(self.manifest,self.root)
        self.assertTrue(all(x["status"]=="verified" for x in s["tasks"].values()))
        self.assertEqual(s,verify_snapshot(s))

    def test_all_reuse(self):
        s=capture(self.manifest,self.root)
        self.assertEqual(plan(s,self.manifest,self.root)["counts"],{"reuse":4,"redo":0,"review":0})

    def test_notes_are_display_only_and_escaped(self):
        baseline = capture(self.manifest, self.root)
        annotated = copy.deepcopy(self.manifest)
        annotated["requirements"][0]["note"] = "Review <draft> & approve"
        annotated["sources"][0]["note"] = "Export from billing"
        annotated["tasks"][0]["note"] = "Ask <script> about totals"
        added = plan(baseline, annotated, self.root)
        self.assertEqual(added["counts"]["reuse"], 4)
        self.assertFalse(any(t["requirement_changes"] for t in added["tasks"]))
        html = html_report(added)
        self.assertEqual(html.count("Review &lt;draft&gt; &amp; approve"), 1)
        self.assertIn("Export from billing", html)
        self.assertIn("Ask &lt;script&gt; about totals", html)
        self.assertNotIn("<script>", html)
        snapshot = capture(annotated, self.root)
        self.assertEqual(verify_snapshot(snapshot)["manifest"], validate(annotated))
        removed = plan(snapshot, self.manifest, self.root)
        self.assertEqual(removed["counts"]["reuse"], 4)
        self.assertNotIn("notes", removed)
        for group in ("requirements", "sources", "tasks"):
            annotated[group][0]["note"] = "Revised"
        edited = plan(snapshot, annotated, self.root)
        self.assertEqual(edited["counts"]["reuse"], 4)
        self.assertNotIn("billing", html_report(edited))
        self.assertEqual(check_plan(edited, snapshot, annotated, self.root)["status"],
                         "matches_current_evidence")
        annotated["requirements"][0]["text"] = "Check all rows"
        self.assertEqual(plan(snapshot, annotated, self.root)["counts"]["redo"], 4)

    def test_requirement_change_transitive(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["requirements"][1]["text"]="Sum active orders only"
        self.assertEqual(self.statuses(plan(s,m,self.root)),{"clean":"reuse","other":"reuse","total":"redo","summary":"redo"})

    def test_source_bytes_change_transitive(self):
        s=capture(self.manifest,self.root)
        (self.root/"raw.csv").write_text("id,amount\n1,10\n2,99\n")
        p=plan(s,self.manifest,self.root)
        self.assertEqual(self.statuses(p),{"clean":"redo","other":"reuse","total":"redo","summary":"redo"})

    def test_source_unavailable_review_propagates(self):
        s=capture(self.manifest,self.root)
        (self.root/"raw.csv").unlink()
        self.assertEqual(self.statuses(plan(s,self.manifest,self.root)),{"clean":"review","other":"reuse","total":"review","summary":"review"})

    def test_modified_artifact_with_passing_check_not_reused(self):
        s=capture(self.manifest,self.root)
        (self.root/"summary.txt").write_text("Edited; total 30")
        self.assertEqual(self.statuses(plan(s,self.manifest,self.root))["summary"],"redo")

    def test_missing_artifact_recomputed(self):
        s=capture(self.manifest,self.root)
        (self.root/"total.json").unlink()
        v=self.statuses(plan(s,self.manifest,self.root))
        self.assertEqual((v["total"],v["summary"]),("redo","redo"))

    def test_check_failed_in_snapshot_blocks_reuse(self):
        (self.root/"total.json").write_text('{"total":999}')
        s=capture(self.manifest,self.root)
        self.assertEqual(s["tasks"]["total"]["status"],"unverified")
        self.assertEqual(s["tasks"]["summary"]["status"],"unverified")
        self.assertEqual(self.statuses(plan(s,self.manifest,self.root))["total"],"review")

    def test_changed_check_definition_invalidates_task(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["tasks"][1]["checks"][0]["value"]=29
        self.assertEqual(self.statuses(plan(s,m,self.root))["total"],"redo")

    def test_missing_baseline_source_cannot_be_reused(self):
        (self.root/"raw.csv").unlink();s=capture(self.manifest,self.root)
        (self.root/"raw.csv").write_text("id,amount\n1,10\n2,20\n")
        self.assertEqual(self.statuses(plan(s,self.manifest,self.root))["clean"],"review")

    def test_title_change_display_only(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["tasks"][0]["title"]="New label";m["title"]="New title"
        self.assertEqual(plan(s,m,self.root)["counts"]["reuse"],4)

    def test_manifest_reordering_no_recompute(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["tasks"].reverse()
        self.assertEqual(plan(s,m,self.root)["counts"]["reuse"],4)

    def test_new_task_missing_output_redo(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["tasks"].append({"id":"new","requirements":["r2"],"sources":[],"depends_on":[],"artifact":"new.txt","checks":[{"kind":"nonempty"}]})
        self.assertEqual(self.statuses(plan(s,m,self.root))["new"],"redo")

    def test_removed_tasks_not_deleted(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["tasks"]=[x for x in m["tasks"] if x["id"]!="other"]
        p=plan(s,m,self.root)
        self.assertEqual(p["removed_tasks"],["other"])
        self.assertTrue((self.root/"other.txt").exists())

    def test_project_mismatch(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["project"]="other"
        with self.assertRaisesRegex(IngError,"project"): plan(s,m,self.root)

    def test_snapshot_tamper_rejected(self):
        s=capture(self.manifest,self.root);s["tasks"]["total"]["status"]="unverified"
        with self.assertRaisesRegex(IngError,"checksum"): verify_snapshot(s)

    def test_inconsistent_snapshot_even_with_rehashed_body(self):
        s=capture(self.manifest,self.root);s["tasks"]["total"]["checks"][0]["passed"]=False
        s["tasks"]["total"]["checks"][0]["reason"]="predicate_false"
        s["snapshot_sha256"]=digest({k:v for k,v in s.items() if k!="snapshot_sha256"})
        with self.assertRaisesRegex(IngError,"inconsistent"): verify_snapshot(s)

    def test_artifact_symlink_denied(self):
        try: (self.root/"alias").symlink_to(self.root/"raw.csv")
        except (OSError,NotImplementedError): self.skipTest("symlinks unavailable")
        obs,data=LocalWorkspace(self.root).observe("alias")
        self.assertEqual(obs.reason,"symlink");self.assertIsNone(data)

    def test_directory_symlink_denied(self):
        try: (self.root/"dir").symlink_to(self.root,target_is_directory=True)
        except (OSError,NotImplementedError): self.skipTest("symlinks unavailable")
        obs,data=LocalWorkspace(self.root).observe("dir/raw.csv")
        self.assertEqual(obs.reason,"symlink");self.assertIsNone(data)

    def test_directory_not_regular(self):
        (self.root/"dir").mkdir()
        self.assertEqual(LocalWorkspace(self.root).observe("dir")[0].reason,"not_regular_file")

    def test_large_sparse_file_rejected_without_read(self):
        with (self.root/"large").open("wb") as f: f.truncate(MAX_ARTIFACT_BYTES+1)
        self.assertEqual(LocalWorkspace(self.root).observe("large")[0].reason,"file_size_limit")

    def test_csv_rows(self):
        self.assertTrue(evaluate(b'a,b\n1,2\n3,4\n',[{"kind":"csv_rows","min":2,"max":2}])[0]["passed"])
        self.assertFalse(evaluate(b'a,b\n1\n',[{"kind":"csv_rows","min":1,"max":2}])[0]["passed"])

    def test_byte_size_inclusive_bounds(self):
        rule = check({"kind": "byte_size", "min": 2, "max": 4})
        for data, expected in ((b'x', False), (b'xx', True), (b'xxxx', True), (b'xxxxx', False)):
            self.assertEqual(evaluate(data, [rule])[0]["passed"], expected)
        for invalid in ({"min": -1, "max": 2}, {"min": 3, "max": 2}, {"min": True, "max": 2},
                        {"min": 0, "max": MAX_ARTIFACT_BYTES + 1}):
            with self.assertRaises(IngError):
                check({"kind": "byte_size", **invalid})

    def test_csv_sum_exact_integer(self):
        rule=[{"kind":"csv_sum","column":"amount","equals":30}]
        self.assertTrue(evaluate(b'id,amount\n1,10\n2,20\n',rule)[0]["passed"])
        for raw in [b'id,amount\n1,10.0\n2,20\n',b'amount,amount\n10,20\n',b'junk\n30\n']:
            self.assertFalse(evaluate(raw,rule)[0]["passed"])

    def test_json_check_strict_types(self):
        self.assertFalse(evaluate(b'{"x":true}',[{"kind":"json_equals","pointer":"/x","value":1}])[0]["passed"])

    def test_json_pointer_escapes(self):
        self.assertTrue(evaluate(b'{"a/b":{"x~y":[9]}}',[{"kind":"json_equals","pointer":"/a~1b/x~0y/0","value":9}])[0]["passed"])

    def test_html_escapes_content(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["title"]="<script>alert(1)</script>"
        html=html_report(plan(s,m,self.root))
        self.assertNotIn("<script>",html);self.assertIn("&lt;script&gt;",html)
        self.assertIn("Content-Security-Policy",html)
        self.assertIn("<svg",html)
        self.assertIn("Dependency map",html)

    def test_html_shows_requirement_change_side_by_side(self):
        s=capture(self.manifest,self.root)
        m=copy.deepcopy(self.manifest);m["requirements"][1]["text"]="Sum active <b>orders</b> only"
        p=plan(s,m,self.root)
        total=[x for x in p["tasks"] if x["id"]=="total"][0]
        self.assertEqual(total["requirement_changes"],
                         [{"id":"r2","before":"Sum all orders","after":"Sum active <b>orders</b> only"}])
        html=html_report(p)
        self.assertIn("BEFORE",html);self.assertIn("AFTER",html)
        self.assertIn("<del>all orders</del>",html)
        self.assertIn("<ins>active &lt;b&gt;orders&lt;/b&gt; only</ins>",html)
        self.assertNotIn("<b>orders</b>",html)

    def test_text_report_explicit_not_execution(self):
        s=capture(self.manifest,self.root)
        self.assertIn("No task has been run",text_report(plan(s,self.manifest,self.root)))

    def test_random_dags_against_independent_oracle(self):
        rng=random.Random(84)
        for trial in range(20):
            nodes=[]
            for i in range(18):
                deps=[f"t{j}" for j in range(i) if rng.random()<0.15]
                nodes.append({"id":f"t{i}","requirements":["r1"] if rng.random()<0.25 else ["r2"],"sources":[],"depends_on":deps,"artifact":f"{i}.txt","checks":[{"kind":"nonempty"}]})
                (self.root/f"{i}.txt").write_text(str(i))
            current={"format":"ing/1","project":"graph","requirements":[{"id":"r1","text":"a"},{"id":"r2","text":"b"}],"sources":[],"tasks":nodes}
            s=capture(current,self.root);changed=copy.deepcopy(current);changed["requirements"][0]["text"]="changed"
            expected=set(n["id"] for n in nodes if "r1" in n["requirements"])
            # Independent fixed-point propagation rather than engine's topological scan.
            while True:
                new={n["id"] for n in nodes if any(d in expected for d in n["depends_on"])}|expected
                if new==expected: break
                expected=new
            got={n["id"] for n in plan(s,changed,self.root)["tasks"] if n["status"]=="redo"}
            self.assertEqual(expected,got,f"trial {trial}")


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def call(self,*args):
        return subprocess.run([sys.executable,"-m","ing",*args],cwd=self.root,
                              text=True,capture_output=True,env={**os.environ,"PYTHONPATH":str(Path(__file__).resolve().parents[1]/"src")},timeout=20)
    def test_full_cli_workflow(self):
        self.assertEqual(self.call("init","--project","work","--out","work.ing").returncode,0)
        self.assertEqual(self.call("validate","work.ing").returncode,0)
        (self.root/"report.txt").write_text("Report ready")
        self.assertEqual(self.call("snapshot","work.ing","--out","snapshot.json").returncode,0)
        self.assertEqual(self.call("verify","snapshot.json").returncode,0)
        p=self.call("plan","snapshot.json","work.ing","--out","review.html","--format","html")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn("REUSE",(self.root/"review.html").read_text())
        m=json.loads((self.root/"work.ing").read_text()); m["requirements"][0]["text"]="Changed"
        (self.root/"changed.ing").write_text(json.dumps(m))
        p=self.call("plan","snapshot.json","changed.ing","--format","json")
        self.assertEqual(p.returncode,3,p.stderr);self.assertEqual(json.loads(p.stdout)["counts"]["redo"],1)
    def test_html_report_shows_folded_current_artifact_evidence(self):
        m = manifest()
        m["tasks"][2]["checks"].insert(0, {"kind": "nonempty"})
        m["tasks"][2]["title"] = "Summary <script>"
        (self.root / "work.ing").write_text(json.dumps(m), encoding="utf-8")
        for name, content in {"raw.csv": "id,amount\n1,10\n2,20\n",
                              "clean.csv": "id,amount\n1,10\n2,20\n",
                              "total.json": '{"total":30}',
                              "summary.txt": "Total = 30", "other.txt": "Ready"}.items():
            (self.root / name).write_text(content, encoding="utf-8")
        self.assertEqual(self.call("snapshot", "work.ing", "--out", "baseline.json").returncode, 0)
        changed = b"<script>fictional artifact contents</script>"
        (self.root / "summary.txt").write_bytes(changed)
        (self.root / "other.txt").write_bytes(b"")
        (self.root / "total.json").unlink()

        result = self.call("plan", "baseline.json", "work.ing", "--format", "html", "--out", "evidence.html")
        self.assertEqual(result.returncode, 3, result.stderr)
        html = (self.root / "evidence.html").read_text(encoding="utf-8")
        articles = re.findall(r'<article[^>]*>(.*?)</article>', html, re.S)
        self.assertEqual(len(articles), 4)
        evidence = {}
        for task_id in ("clean", "total", "summary", "other"):
            article = next(a for a in articles if f'>{task_id} · ' in a)
            blocks = re.findall(r'<details><summary>Artifact evidence</summary>(.*?)</details>', article, re.S)
            self.assertEqual(len(blocks), 1, task_id)
            evidence[task_id] = blocks[0]
        self.assertIn("Check 1: csv_rows — PASS", evidence["clean"])
        self.assertIn("Artifact unavailable: missing", evidence["total"])
        self.assertIn("Checks not evaluated.", evidence["total"])
        self.assertIn(f"{len(changed)} bytes", evidence["summary"])
        self.assertIn(f'<code>{hashlib.sha256(changed).hexdigest()[:12]}</code>', evidence["summary"])
        self.assertNotIn(hashlib.sha256(changed).hexdigest(), evidence["summary"])
        self.assertIn("Check 1: nonempty — PASS", evidence["summary"])
        self.assertIn("Check 2: text_contains — FAIL (predicate false)", evidence["summary"])
        self.assertIn("0 bytes", evidence["other"])
        self.assertIn(f'<code>{hashlib.sha256(b"").hexdigest()[:12]}</code>', evidence["other"])
        self.assertIn("Check 1: nonempty — FAIL (predicate false)", evidence["other"])
        self.assertNotIn("fictional artifact contents", html)
        self.assertNotIn("<script>", html)
        self.assertIn("Summary &lt;script&gt;", html)
        self.assertIn("Content-Security-Policy", html)

    def test_plan_exit_zero_with_work(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Report ready")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json").returncode,0)
        self.assertEqual(self.call("plan","baseline.json","work.ing").returncode,0)
        m=json.loads((self.root/"work.ing").read_text())
        m["requirements"][0]["text"]="Changed"
        (self.root/"changed.ing").write_text(json.dumps(m))
        self.assertEqual(self.call("plan","baseline.json","changed.ing").returncode,3)
        self.assertEqual(self.call("plan","baseline.json","changed.ing","--exit-zero").returncode,0)
    def test_plan_exit_zero_nothing_to_do(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Report ready")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json").returncode,0)
        self.assertEqual(self.call("plan","baseline.json","work.ing").returncode,0)
        self.assertEqual(self.call("plan","baseline.json","work.ing","--exit-zero").returncode,0)
    def test_plan_exit_zero_review(self):
        self.call("init","--out","work.ing")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json").returncode,4)
        self.assertEqual(self.call("plan","baseline.json","work.ing").returncode,4)
        self.assertEqual(self.call("plan","baseline.json","work.ing","--exit-zero").returncode,0)
    def test_plan_exit_zero_real_error(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Report ready")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json").returncode,0)
        (self.root/"bad.ing").write_text('{"format":"ing/9"}')
        r=self.call("plan","baseline.json","bad.ing","--exit-zero")
        self.assertEqual(r.returncode,2)
        self.assertIn("ing:",r.stderr)
    def test_no_overwrite(self):
        (self.root/"existing").write_text("preserve")
        r=self.call("init","--out","existing")
        self.assertEqual(r.returncode,2);self.assertEqual((self.root/"existing").read_text(),"preserve")
    def test_unverified_snapshot_exit_code(self):
        self.call("init","--out","work.ing")
        r=self.call("snapshot","work.ing","--out","baseline.json")
        self.assertEqual(r.returncode,4);self.assertTrue((self.root/"baseline.json").exists())
    def test_bad_manifest_error(self):
        (self.root/"bad.ing").write_text('{"format":"ing/9"}')
        r=self.call("validate","bad.ing")
        self.assertEqual(r.returncode,2);self.assertIn("ing:",r.stderr)
    def test_schema_cli(self):
        r=self.call("schema","manifest")
        self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)["title"],"ING 1 Manifest")
    def test_check_plan_cli(self):
        self.assertEqual(self.call("init","--out","work.ing").returncode,0)
        (self.root/"report.txt").write_text("Report ready")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json").returncode,0)
        self.assertEqual(self.call("plan","baseline.json","work.ing","--format","json","--out","plan.json").returncode,0)
        r=self.call("check-plan","baseline.json","work.ing","plan.json")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"],"matches_current_evidence")
        (self.root/"report.txt").write_text("Report changed")
        r=self.call("check-plan","baseline.json","work.ing","plan.json")
        self.assertEqual(r.returncode,5,r.stderr)
        self.assertEqual(json.loads(r.stdout)["counts"]["redo"],1)

    def test_check_plan_edited_report(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Ready")
        self.call("snapshot","work.ing","--out","baseline.json")
        self.call("plan","baseline.json","work.ing","--format","json","--out","plan.json")
        p=json.loads((self.root/"plan.json").read_text())
        p["counts"]["reuse"]=0
        (self.root/"plan.json").write_text(json.dumps(p))
        self.assertEqual(self.call("check-plan","baseline.json","work.ing","plan.json").returncode,5)

    def test_check_changed_plan_can_match_without_reuse(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Ready")
        self.call("snapshot","work.ing","--out","baseline.json")
        (self.root/"report.txt").write_text("Changed")
        self.assertEqual(self.call("plan","baseline.json","work.ing","--format","json","--out","plan.json").returncode,3)
        r=self.call("check-plan","baseline.json","work.ing","plan.json")
        self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout)["counts"]["redo"],1)

    def test_absolute_manifest_in_another_folder(self):
        external = self.root / "Local files – 数据"
        external.mkdir()
        m = external / "work.ing"
        self.assertEqual(self.call("init","--out",str(m)).returncode,0)
        (external/"report.txt").write_text("Ready",encoding="utf-8")
        baseline = self.root/"baseline.json"
        r=self.call("snapshot",str(m),"--out",str(baseline))
        self.assertEqual(r.returncode,0,r.stderr)
        r=self.call("plan",str(baseline),str(m),"--format","json")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["counts"]["reuse"],1)

    def test_explicit_workspace_override(self):
        data = self.root / "other files"
        data.mkdir()
        self.call("init","--out","work.ing")
        (data/"report.txt").write_text("Ready",encoding="utf-8")
        r=self.call("snapshot","work.ing","--root",str(data),"--out","baseline.json")
        self.assertEqual(r.returncode,0,r.stderr)

    def test_portable_output_is_exclusive(self):
        out=self.root/"portable file.ing"
        self.assertEqual(self.call("init","--portable-output","--out",str(out)).returncode,0)
        first=out.read_bytes()
        self.assertEqual(self.call("init","--project","other","--portable-output","--out",str(out)).returncode,2)
        self.assertEqual(out.read_bytes(),first)

    def test_portable_output_snapshot_and_plan(self):
        self.call("init","--out","work.ing","--portable-output")
        (self.root/"report.txt").write_text("Ready",encoding="utf-8")
        self.assertEqual(self.call("snapshot","work.ing","--out","baseline.json","--portable-output").returncode,0)
        self.assertEqual(self.call("plan","baseline.json","work.ing","--out","plan.json","--format","json","--portable-output").returncode,0)
        self.assertEqual(self.call("check-plan","baseline.json","work.ing","plan.json").returncode,0)

    def test_snapshot_label_and_reports(self):
        self.call("init","--out","work.ing")
        (self.root/"report.txt").write_text("Ready",encoding="utf-8")
        # Without --label, repeated captures are byte-identical and omit label fields.
        self.assertEqual(self.call("snapshot","work.ing","--out","b1.json").returncode,0)
        self.assertEqual(self.call("snapshot","work.ing","--out","b2.json").returncode,0)
        self.assertEqual((self.root/"b1.json").read_bytes(),(self.root/"b2.json").read_bytes())
        self.assertNotIn("label",json.loads((self.root/"b1.json").read_text(encoding="utf-8")))
        unlabeled_plan=json.loads(self.call("plan","b1.json","work.ing","--format","json").stdout)
        self.assertNotIn("baseline_label",unlabeled_plan)
        self.assertNotIn("Baseline:",self.call("plan","b1.json","work.ing","--format","text").stdout)
        # With --label, snapshot verifies, plan carries baseline_label, and reports escape HTML.
        label="2027-01-01 <rev1>"
        self.assertEqual(self.call("snapshot","work.ing","--label",label,"--out","labeled.json").returncode,0)
        self.assertEqual(self.call("verify","labeled.json").returncode,0)
        snap=json.loads((self.root/"labeled.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["label"],label)
        labeled_plan=json.loads(self.call("plan","labeled.json","work.ing","--format","json").stdout)
        self.assertEqual(labeled_plan["baseline_label"],label)
        self.assertIn(f"Baseline: {label}",self.call("plan","labeled.json","work.ing","--format","text").stdout)
        html=self.call("plan","labeled.json","work.ing","--format","html").stdout
        self.assertIn("Baseline label: 2027-01-01 &lt;rev1&gt;",html)
        self.assertNotIn("<rev1>",html)
        # Invalid labels fail cleanly.
        for bad in ("", "   ", "x"*257):
            self.assertEqual(self.call("snapshot","work.ing","--label",bad).returncode,2)
        loaded=json.loads((self.root/"work.ing").read_text(encoding="utf-8"))
        with self.assertRaises(IngError):
            capture(loaded,self.root,label="a\0b")
        snap["label"]="tampered"
        with self.assertRaises(IngError):
            verify_snapshot(snap)
        rehashed={k:v for k,v in snap.items() if k!="snapshot_sha256"}
        rehashed["label"]="   "
        rehashed["snapshot_sha256"]=digest(rehashed)
        with self.assertRaises(IngError):
            verify_snapshot(rehashed)

    def test_version(self):
        self.assertIn("0.1.2",self.call("--version").stdout)


if __name__ == "__main__":
    unittest.main()
