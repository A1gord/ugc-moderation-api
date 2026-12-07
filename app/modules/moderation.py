import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.models.enum import ModerationCategory, ModerationDecision
from app.models.schemas.response import ModerateResponse


class Moderator:
    """Run the fine-tuned classifier and apply its saved calibration policy."""

    def __init__(
        self, artifacts_dir: Path, threads: int, executor: ThreadPoolExecutor
    ) -> None:
        policy = json.loads((artifacts_dir / "policy.json").read_text(encoding="utf-8"))
        model_name = policy["winner"]
        self._threshold = policy["thresholds"][model_name][policy["selected_scenario"]]
        self._max_length = policy["max_length"]
        self._executor = executor

        torch.set_num_threads(threads)
        model_dir = artifacts_dir / model_name / "model"
        self._tokenizer = AutoTokenizer.from_pretrained(
            model_dir, local_files_only=True
        )
        self._model = AutoModelForSequenceClassification.from_pretrained(
            model_dir, local_files_only=True, use_safetensors=True
        ).eval()
        self._calibrator = joblib.load(
            artifacts_dir / f"{model_name}_calibrator.joblib"
        )

    async def moderate(self, text: str) -> ModerateResponse:
        """Classify a comment off the event loop with one inference at a time."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, self._moderate, text)

    @torch.inference_mode()
    def _moderate(self, text: str) -> ModerateResponse:
        inputs = self._tokenizer(
            text,
            truncation=True,
            max_length=self._max_length,
            return_token_type_ids=False,
            return_tensors="pt",
        )
        logits = self._model(**inputs).logits.float()
        margin = (logits[:, 1] - logits[:, 0]).numpy().reshape(-1, 1)
        p_toxic = float(self._calibrator.predict_proba(margin)[0, 1])

        if p_toxic >= self._threshold:
            return ModerateResponse(
                decision=ModerationDecision.BLOCK,
                categories=[ModerationCategory.TOXICITY],
                confidence=p_toxic,
            )
        return ModerateResponse(
            decision=ModerationDecision.ALLOW, categories=[], confidence=1 - p_toxic
        )
