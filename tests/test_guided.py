"""Exercise the exact local operations used by the optional GUI, headlessly."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ing.model import IngError
from ing.health import health
from ing.workspace_ui import calculate, rows, serialize_result
from ing.cli import emit

class GuidedTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"My work – 测试"
        shutil.copytree(Path(__file__).resolve().parents[1]/"examples"/"report", self.root)
        self.original=self.root/"original.ing"
        self.changed=self.root/"changed.ing"
        self.baseline=self.root/"baseline.json"
    def tearDown(self): self.temp.cleanup()
    def test_health(self):
        self.assertTrue(health(self.root)["workspace_readable"])
        self.assertFalse(health(self.root/"absent")["workspace_is_directory"])
    def test_validate(self):
        output=calculate("validate",str(self.original))
        self.assertEqual(output["kind"],"validation")
        self.assertEqual(len(rows(output)),4)
    def test_capture_compare_and_exports(self):
        result=calculate("capture",str(self.original))
        self.assertEqual(result["kind"],"snapshot")
        self.assertTrue(all(row[1]=="Verified" for row in rows(result)))
        emit(serialize_result(result,"json"),str(self.baseline),True)
        plan=calculate("compare",str(self.changed),None,str(self.baseline))
        self.assertEqual(plan["data"]["counts"],{"reuse":2,"redo":2,"review":0})
        self.assertEqual(len(rows(plan)),4)
        self.assertIn("Dependency map",serialize_result(plan,"html"))
        self.assertEqual(json.loads(serialize_result(plan,"json"))["counts"]["reuse"],2)
        output=self.root/"report.html"
        emit(serialize_result(plan,"html"),str(output),True)
        before=output.read_bytes()
        with self.assertRaises(IngError):
            emit(serialize_result(plan,"html"),str(output),True)
        self.assertEqual(before,output.read_bytes())
    def test_capture_with_missing_dependency(self):
        (self.root/"orders.csv").unlink()
        result=calculate("capture",str(self.original))
        self.assertIn("Review",[r[1] for r in rows(result)])
    def test_missing_selected_manifest(self):
        with self.assertRaises(IngError): calculate("validate","")
    def test_compare_requires_baseline(self):
        with self.assertRaisesRegex(IngError,"baseline"): calculate("compare",str(self.changed))
    def test_invalid_baseline(self):
        self.baseline.write_text('{"format":"unknown"}',encoding="utf-8")
        with self.assertRaises(IngError): calculate("compare",str(self.changed),None,str(self.baseline))
    def test_validation_cannot_export(self):
        with self.assertRaises(IngError): serialize_result(calculate("validate",str(self.original)),"json")
    def test_oversize_result_not_exported(self):
        result=calculate("capture",str(self.original))
        with patch("ing.workspace_ui.MAX_SNAPSHOT_BYTES",16):
            with self.assertRaises(IngError): serialize_result(result,"json")

if __name__=="__main__":unittest.main()
