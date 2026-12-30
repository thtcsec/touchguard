"""Create the release-only CPU pack from the frozen local export and pinned encoder."""

from pathlib import Path
import json
import shutil
import sys
from hashlib import sha256

import torch

from .vision21 import network


class SparshPool(torch.nn.Module):
    def __init__(self, encoder):
        super().__init__()
        self.encoder = encoder

    def forward(self, x):
        patches = self.encoder.forward_features(x)["x_norm_patchtokens"]
        return patches.mean(dim=1)


def build(pack, source, out):
    out.mkdir(exist_ok=True, parents=True)
    records = json.loads((pack / "pack.json").read_text())
    for name, digest in records["hashes"].items():
        assert sha256((pack / name).read_bytes()).hexdigest() == digest
        if name.endswith(".npz"):
            shutil.copyfile(pack / name, out / name)
    torch.set_num_threads(3)
    for name in ["resnet18", "efficientnet_b0", "sparsh"]:
        print(name, flush=True)
        if name == "sparsh":
            model = SparshPool(network(source, name, "cpu"))
            example = torch.zeros(2, 6, 320, 240)
        else:
            model = network(pack, name, "cpu")
            example = torch.zeros(4, 3, 224, 224)
        torch.onnx.export(
            model.eval(),
            example,
            str(out / (name + ".onnx")),
            opset_version=17,
            input_names=["frames"],
            output_names=["scores"],
        )
    hashes = {
        path.name: sha256(path.read_bytes()).hexdigest()
        for path in sorted(out.iterdir())
        if path.suffix in (".npz", ".onnx")
    }
    records["hashes"] = hashes
    records["bundle"] = sha256(
        json.dumps([hashes, records["metrics"]], sort_keys=True).encode()
    ).hexdigest()
    (out / "pack.json").write_text(json.dumps(records, indent=2))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
