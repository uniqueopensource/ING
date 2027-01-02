"""Check the published schemas against concrete reference outputs."""
import json
import unittest
from pathlib import Path
from ing import validate, capture, plan

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "report"

class SchemaTests(unittest.TestCase):
    def test_single_schema_sources(self):
        for kind in ("manifest", "snapshot", "plan"):
            name = f"{kind}.schema.json"
            self.assertEqual((ROOT/"spec"/name).read_bytes(), (ROOT/"src"/"ing"/"schemas"/name).read_bytes())

    def test_actual_manifest_snapshot_and_plan_schema(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("optional jsonschema test dependency unavailable")
        old=json.loads((FIXTURE/"original.ing").read_text())
        new=json.loads((FIXTURE/"changed.ing").read_text())
        for group in ("requirements", "sources", "tasks"):
            old[group][0]["note"] = "Original note"
            new[group][0]["note"] = "Updated note"
        m=validate(old); s=capture(m,FIXTURE,label="2027-01-01"); p=plan(s,new,FIXTURE)
        for kind,instance in [("manifest",m),("snapshot",s),("plan",p)]:
            with self.subTest(kind=kind):
                schema=json.loads((ROOT/"spec"/f"{kind}.schema.json").read_text())
                Draft202012Validator.check_schema(schema)
                Draft202012Validator(schema).validate(instance)
