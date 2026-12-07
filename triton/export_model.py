import json
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

import onnx
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


class LogitsModel(torch.nn.Module):
    """Expose only the classification logits as ONNX output."""

    def __init__(self, model: torch.nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(
        self, input_ids: torch.Tensor, attention_mask: torch.Tensor
    ) -> torch.Tensor:
        return self.model(input_ids=input_ids, attention_mask=attention_mask).logits


def export_model(artifacts_dir: Path, output: Path) -> None:
    """Export the selected checkpoint with dynamic batch and token dimensions."""
    policy = json.loads((artifacts_dir / "policy.json").read_text(encoding="utf-8"))
    model_dir = artifacts_dir / policy["winner"] / "model"
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_dir,
        attn_implementation="eager",
        local_files_only=True,
        use_safetensors=True,
    ).eval()
    inputs = tokenizer(
        ["Sample moderation comment", "Another comment for model export"],
        truncation=True,
        max_length=policy["max_length"],
        padding=True,
        return_token_type_ids=False,
        return_tensors="pt",
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary_dir:
        model_path = Path(temporary_dir) / "model.onnx"
        with torch.inference_mode():
            torch.onnx.export(
                LogitsModel(model).eval(),
                (inputs["input_ids"], inputs["attention_mask"]),
                str(model_path),
                input_names=["input_ids", "attention_mask"],
                output_names=["logits"],
                dynamic_axes={
                    "input_ids": {0: "batch", 1: "sequence"},
                    "attention_mask": {0: "batch", 1: "sequence"},
                    "logits": {0: "batch"},
                },
                opset_version=18,
                dynamo=False,
                external_data=False,
            )
        onnx.checker.check_model(str(model_path))
        model_path.replace(output)


if __name__ == "__main__":
    parser = ArgumentParser(description="Export the moderation model for Triton")
    parser.add_argument("artifacts_dir", type=Path)
    parser.add_argument(
        "--output", type=Path, default=Path("data/models/rumodernbert.onnx")
    )
    args = parser.parse_args()
    export_model(args.artifacts_dir, args.output)
