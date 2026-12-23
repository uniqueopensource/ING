"""Read-only evidence collection for the exact native ING 0.1.2 ARM64 image.

Never extracts executable files or publishes an image. A package inventory
and license presence do not establish corresponding-source compliance.
"""
from __future__ import annotations
import hashlib
import io
import json
import pathlib
import posixpath
import re
import subprocess
import sys
import tarfile
import zipfile

REPO="uniqueopensource/ING"
RUN=51356522514
JOB=158665463539
ARTIFACT=17671812947
OUTER="8a4fa78bc83a42b0bbeaf406e924b5140790065d3061a9658a5c41dcbf79f6a2"
INNER="5f2848e1d660b9924afe7aa256efaa3733689a6cfcd231333376427ba1f98912"
IMAGE_ID="sha256:32f6ca69437fd8b16bc92588ec06b85f451fec958c699078813abf5eba592bb4"
BASE="sha256:251373b7c475f5f42f495b820558fab766b6fda7965d759d25db2f27ebbcc617"
BASE_INDEX="sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7"
BASE_ATTESTATION="sha256:02279464a39590853807dcc6b7d5359218bc09e2e2514f547775205f1ed83dbc"
WHEEL="f48163307302a6386db11196866b06b0d1dabfc4457db69924554188f0e2c9c0"

def sha(data):return hashlib.sha256(data).hexdigest()
def api(path):
    return subprocess.check_output(["gh","api",f"repos/{REPO}/{path}"])

def exact_artifact():
    job=json.loads(api(f"actions/jobs/{JOB}"))
    assert job["id"]==JOB and job["run_id"]==RUN and job["status"]=="completed" and job["conclusion"]=="success"
    assert any(step["name"]=="Native CLI smoke test with local read-only synthetic inputs"
               and step["conclusion"]=="success" for step in job["steps"])
    art=json.loads(api(f"actions/artifacts/{ARTIFACT}"))
    assert art["id"]==ARTIFACT and art["workflow_run"]["id"]==RUN and not art["expired"]
    assert art["name"]=="ing-0.1.2-linux-arm64-container-qualified" and art["digest"]=="sha256:"+OUTER
    return api(f"actions/artifacts/{ARTIFACT}/zip")

def package_records(text):
    items=[]
    for para in text.split("\n\n"):
        fields=dict(line.split(": ",1) for line in para.splitlines() if ": " in line and not line[0].isspace())
        if fields.get("Status")!="install ok installed":
            continue
        n,v,a=fields["Package"],fields["Version"],fields["Architecture"]
        match=re.fullmatch(r"([^ ]+)(?: \(([^)]+)\))?",fields.get("Source",n))
        assert match
        items.append({"name":n,"version":v,"architecture":a,"source_package":match.group(1),
                      "source_version":match.group(2) or v})
    return sorted(items,key=lambda x:(x["name"],x["architecture"]))

def inspect_exact(outer):
    assert sha(outer)==OUTER
    z=zipfile.ZipFile(io.BytesIO(outer))
    name="ing-0.1.2-arm64.tar"
    assert set(z.namelist())=={name,"SHA256SUMS","qualification.txt"}
    image=z.read(name)
    assert sha(image)==INNER and z.read("SHA256SUMS").decode().split()==[INNER,name]
    qual=dict(x.split("=",1) for x in z.read("qualification.txt").decode().splitlines())
    assert qual=={"architecture":"arm64","base":BASE,"application_wheel_sha256":WHEEL,
                  "image_id":IMAGE_ID,"tested":"true"}
    t=tarfile.open(fileobj=io.BytesIO(image),mode="r:*")
    manifest=json.load(t.extractfile("manifest.json"));assert len(manifest)==1
    m=manifest[0]
    cfgbytes=t.extractfile(m["Config"]).read();assert "sha256:"+sha(cfgbytes)==IMAGE_ID
    cfg=json.loads(cfgbytes)
    assert cfg["architecture"]=="arm64" and cfg["os"]=="linux"
    assert cfg["config"]["User"]=="10001:10001" and cfg["config"]["Entrypoint"]==["ing"] and cfg["config"]["Cmd"]==["--help"]
    labels=cfg["config"]["Labels"]
    assert labels["org.opencontainers.image.source"]=="https://github.com/uniqueopensource/ING"
    assert labels["org.opencontainers.image.version"]=="0.1.2"
    assert labels["org.opencontainers.image.revision"]=="28f93b6f55e82426b187598fcc4bc10d78228e90"
    notices={};links={};status=None
    for layer in m["Layers"]:
        raw=t.extractfile(layer).read()
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r:*") as lt:
            for member in lt:
                p=member.name.removeprefix("./").lstrip("/")
                # Only known notice/package metadata paths are inspected. No extraction.
                if "/.wh." in p and (p.startswith("usr/share/doc/") or p.startswith("usr/local/lib/python3.13/") or p.startswith("var/lib/dpkg/")):
                    raise ValueError("License/package metadata whiteout needs manual review")
                if p.startswith("usr/share/doc/") and (member.issym() or member.islnk()):
                    dest=member.linkname
                    links[p]=posixpath.normpath(posixpath.join(posixpath.dirname(p),dest) if member.issym() and not dest.startswith("/") else dest.lstrip("/"))
                if not member.isfile():continue
                if p=="var/lib/dpkg/status":
                    status=lt.extractfile(member).read().decode("utf-8")
                elif re.search(r"(^usr/share/doc/[^/]+/copyright$|^usr/local/lib/python3\.13/LICENSE\.txt$|^usr/local/lib/python3\.13/site-packages/[^/]+\.dist-info/(licenses/)?LICENSE[^/]*$)",p):
                    notices[p]=sha(lt.extractfile(member).read())
    assert status
    def resolve(p):
        visited=set()
        for _ in range(10):
            if p in notices:return p
            if p in visited:return None
            visited.add(p)
            prefix=next((k for k in links if p==k or p.startswith(k+"/")),None)
            if prefix is None:return None
            p=links[prefix]+p[len(prefix):]
        return None
    pkgs=package_records(status)
    assert len(pkgs)>80
    for pkg in pkgs:
        notice=resolve(f"usr/share/doc/{pkg['name']}/copyright")
        pkg["notice_path"]=notice
        pkg["notice_sha256"]=notices.get(notice)
        pkg["corresponding_source_verified"]=False
    return {"status":"HOLD_CORRESPONDING_SOURCE_AND_LICENSE_REVIEW",
            "qualification_run":RUN,"job":JOB,"artifact":ARTIFACT,"outer_sha256":OUTER,
            "image_archive_sha256":INNER,"image_config_id":IMAGE_ID,
            "source_release_revision":"28f93b6f55e82426b187598fcc4bc10d78228e90","application_wheel_sha256":WHEEL,
            "official_python_index_digest":BASE_INDEX,"base_manifest_digest":BASE,
            "base_attestation_descriptor_digest":BASE_ATTESTATION,
            "base_attestation_content_verified":False,
            "image_runtime":cfg["config"].get("Env",[]),
            "debian_package_inventory":pkgs,
            "missing_package_notice_paths":[p["name"] for p in pkgs if p["notice_path"] is None],
            "non_debian_notice_paths_and_sha256":{p:h for p,h in notices.items() if p.startswith("usr/local/")},
            "scope":"Exact static archive inventory only; not an SBOM attestation, corresponding-source proof, or legal certification."}

if __name__=="__main__":
    result=inspect_exact(exact_artifact())
    path=pathlib.Path(sys.argv[1]);assert not path.exists()
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(f"Verified exact ARM64 image, inventoried {len(result['debian_package_inventory'])} Debian packages. Publication remains HOLD.")
