"""Build the self-contained model ZIP from a committed tree and a verified ONNX pack."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

FILES = [
    "Start-TouchGuard.cmd",
    "studio.py",
    "requirements-release.txt",
    "requirements-studio.txt",
    "QUICKSTART-VI.md",
    "STUDIO.md",
    "MODEL-NOTICES.md",
    "SPARSH-LICENSE.md",
    "docs/studio-v21.md",
    "reports/v2.1",
    "src/touchguard/studio",
    "src/touchguard/*.py",
]


def build(folder, target):
    root = "TouchGuard-Studio-v2.1.0/"
    records = json.loads((folder / "pack.json").read_text())
    models = {"pack.json": (folder / "pack.json").read_bytes()}
    for name, digest in records["hashes"].items():
        if Path(name).name != name or not name.endswith((".npz", ".onnx")):
            raise ValueError(name)
        data = (folder / name).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(name)
        models[name] = data
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", "HEAD", "--", *FILES]
    )
    with (
        ZipFile(BytesIO(archive)) as source,
        ZipFile(target, "x", compression=ZIP_DEFLATED) as dest,
    ):
        code = source.read("src/touchguard/studio/runtime.py")
        if records["bundle"].encode() not in code:
            raise ValueError("Runtime and pack differ")
        for name in source.namelist():
            if not name.endswith("/"):
                data = source.read(name)
                if name.endswith(".cmd"):
                    data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                dest.writestr(ZipInfo(root + name), data, compress_type=ZIP_DEFLATED)
        for name, data in models.items():
            dest.writestr(
                ZipInfo(root + "models/" + name), data, compress_type=ZIP_DEFLATED
            )
    with ZipFile(target) as result:
        if result.testzip():
            raise ValueError("ZIP integrity failure")
    print(sha256(target.read_bytes()).hexdigest(), target.name)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
