import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import gdown

from export_model import export_model

artifacts = Path("/models-cache")
onnx_model = artifacts / "rumodernbert.onnx"
policy_path = artifacts / "policy.json"
artifacts.mkdir(parents=True, exist_ok=True)

needs_download = not policy_path.is_file()
if not needs_download:
    existing_policy = json.loads(policy_path.read_text(encoding="utf-8"))
    existing_name = existing_policy["winner"]
    needs_download = not all(
        path.is_file()
        for path in (
            artifacts / f"{existing_name}_calibrator.joblib",
            artifacts / existing_name / "model" / "tokenizer.json",
        )
    )
    if not onnx_model.is_file():
        model_dir = artifacts / existing_name / "model"
        needs_download = needs_download or not all(
            (model_dir / name).is_file()
            for name in ("config.json", "model.safetensors", "tokenizer_config.json")
        )

if needs_download:
    url = os.environ["MODEL_GOOGLE_DRIVE_URL"]
    with TemporaryDirectory(dir=artifacts) as temporary_dir:
        downloaded = Path(temporary_dir)
        files = gdown.download_folder(url=url, quiet=True, skip_download=True)
        policies = [item for item in files if item.path == "policy.json"]
        if len(policies) != 1:
            raise RuntimeError(
                "Google Drive folder must contain exactly one policy.json"
            )
        source = downloaded
        gdown.download(id=policies[0].id, output=str(source / "policy.json"))
        policy = json.loads((source / "policy.json").read_text(encoding="utf-8"))
        model_name = policy["winner"]
        required = [
            Path("policy.json"),
            Path(f"{model_name}_calibrator.joblib"),
            Path(model_name) / "model" / "config.json",
            Path(model_name) / "model" / "model.safetensors",
            Path(model_name) / "model" / "tokenizer.json",
            Path(model_name) / "model" / "tokenizer_config.json",
        ]
        by_path = {item.path: item.id for item in files}
        for path in required[1:]:
            if path.as_posix() not in by_path:
                raise FileNotFoundError(f"Missing model artifact: {path}")
            target = source / path
            target.parent.mkdir(parents=True, exist_ok=True)
            gdown.download(id=by_path[path.as_posix()], output=str(target))
        for path in required[1:]:
            destination = artifacts / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / path, destination)
        shutil.copy2(source / "policy.json", policy_path)

policy = json.loads(policy_path.read_text(encoding="utf-8"))
model_name = policy["winner"]
if model_name != "rumodernbert":
    raise ValueError(f"Unsupported model in policy.json: {model_name}")
required = [
    artifacts / f"{model_name}_calibrator.joblib",
    artifacts / model_name / "model" / "tokenizer.json",
]
if not all(path.is_file() for path in required):
    raise FileNotFoundError("Model calibrator or tokenizer is missing")

if onnx_model.is_file():
    print(f"ONNX model already exists: {onnx_model}")
else:
    print("Exporting the selected model to ONNX")
    export_model(artifacts, onnx_model)
