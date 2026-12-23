"""Bounded synthetic change-impact benchmark. No workload is executed."""
import json
import tempfile
import time
from pathlib import Path
from copy import deepcopy
from ing import capture, plan

def main():
    with tempfile.TemporaryDirectory() as root:
        d=Path(root)
        reqs=[{"id":f"r{x}","text":f"Rule {x}"} for x in range(10)]
        tasks=[]
        for group in range(10):
            for step in range(100):
                name=f"g{group}t{step}"
                artifact=name+".txt"
                (d/artifact).write_text(f"Synthetic artifact {name}\n")
                tasks.append({"id":name,"requirements":[f"r{group}"] if step==0 else [],"sources":[],"depends_on":[f"g{group}t{step-1}"] if step else [],"artifact":artifact,"checks":[{"kind":"nonempty"}]})
        m={"format":"ing/1","project":"benchmark","requirements":reqs,"sources":[],"tasks":tasks}
        t=time.monotonic();baseline=capture(m,d);capture_ms=round((time.monotonic()-t)*1000,2)
        n=deepcopy(m); n["requirements"][0]["text"]="Rule 0 updated"
        runs=[]
        for _ in range(3):
            t=time.monotonic();res=plan(baseline,n,d);runs.append(round((time.monotonic()-t)*1000,2))
            assert res["counts"]=={"reuse":900,"redo":100,"review":0}
        print(json.dumps({"scope":"synthetic 1000-task dependency graph, no actual work executed","tasks":1000,"capture_ms":capture_ms,
                          "plan_ms":runs,"planned_status":res["counts"],"planned_reuse_percent":90},indent=2))
if __name__=="__main__":
    main()
