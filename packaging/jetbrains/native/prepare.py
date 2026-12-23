"""Prepare the independently reviewed licensed ZIP in a disposable synthetic IDE profile."""
import hashlib
import io
import os
from pathlib import Path
from zipfile import ZipFile

temp = Path(os.environ["RUNNER_TEMP"])
root = temp / "ing-native"
archive_path = temp / "ing-licensed-artifact" / "ing-jetbrains-qualified-candidate" / "distributions" / "ing-jetbrains-0.1.2.zip"
archive = archive_path.read_bytes()
digest = "69f6635edbc4793780b8b1c2bb380687f9bf0851124c106d1026f1c9a420d0b2"
assert len(archive) == 10928
assert hashlib.sha256(archive).hexdigest() == digest
with ZipFile(io.BytesIO(archive)) as z:
    assert set(z.namelist()) == {
        "ing-jetbrains/", "ing-jetbrains/LICENSE", "ing-jetbrains/lib/",
        "ing-jetbrains/lib/ing-jetbrains-0.1.2.jar",
    }
    license_bytes = z.read("ing-jetbrains/LICENSE")
    assert hashlib.sha256(license_bytes).hexdigest() == "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
    jar = z.read("ing-jetbrains/lib/ing-jetbrains-0.1.2.jar")
    with ZipFile(io.BytesIO(jar)) as j:
        schema = j.read("schemas/ing-1-manifest.schema.json")
        assert hashlib.sha256(schema).hexdigest() == "3ac5a544a437b9ceb84ccef22acc13992f9692011add867e7d99348f7cd402c6"
    plugin = root / "plugins" / "ing-jetbrains"
    (plugin / "lib").mkdir(parents=True)
    (plugin / "LICENSE").write_bytes(license_bytes)
    (plugin / "lib" / "ing-jetbrains-0.1.2.jar").write_bytes(jar)
for name in ("home", "config", "system", "log", "project", "evidence"):
    (root / name).mkdir(exist_ok=True)
(root / "project" / "completion.ing").write_text('{""}\n', encoding="utf-8")
(root / "project" / "invalid.ing").write_text('{"format": 123, "project":"example", "requirements":[], "sources":[], "tasks":[]}\n', encoding="utf-8")
(root / "project" / "ordinary.json").write_text('{"ordinary":true}\n', encoding="utf-8")
(root / "idea.properties").write_text("".join(
    f"idea.{key}.path={root / key}\n" for key in ("config", "system", "plugins", "log")
), encoding="utf-8")
(root / "evidence" / "plugin-sha256.txt").write_text(digest + "\n", encoding="utf-8")
