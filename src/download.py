"""Pre-cache approved model revisions for isolated offline execution."""
import json
from pathlib import Path
from huggingface_hub import snapshot_download

if __name__=="__main__":
    for name,revision in json.loads(Path("models.json").read_text(encoding="utf-8-sig")).items():
        snapshot_download(name,revision=revision,allow_patterns=["*.json","*.txt","*.model","model.safetensors"],
                          ignore_patterns=["onnx/*","openvino/*"])
