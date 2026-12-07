import json
from pathlib import Path

import httpx
import joblib
import numpy as np
from fastapi import HTTPException, status
from tokenizers import Tokenizer

from app.models.enum import ModerationCategory, ModerationDecision
from app.models.schemas.response import ModerateResponse
from app.modules.logger import LOGGER


class Moderator:
    """Run the fine-tuned classifier and apply its saved calibration policy."""

    def __init__(self, artifacts_dir: Path, client: httpx.AsyncClient) -> None:
        policy = json.loads((artifacts_dir / "policy.json").read_text(encoding="utf-8"))
        model_name = policy["winner"]
        self._threshold = policy["thresholds"][model_name][policy["selected_scenario"]]
        self._client = client
        self._model_path = f"/v2/models/{model_name}"

        tokenizer_path = artifacts_dir / model_name / "model" / "tokenizer.json"
        self._tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self._tokenizer.enable_truncation(max_length=policy["max_length"])
        self._calibrator = joblib.load(
            artifacts_dir / f"{model_name}_calibrator.joblib"
        )

    async def is_ready(self) -> bool:
        """Check that Triton has loaded the classifier."""
        try:
            response = await self._client.get(f"{self._model_path}/ready", timeout=1.0)
        except httpx.RequestError:
            return False
        return response.is_success

    async def moderate(self, text: str) -> ModerateResponse:
        """Classify a comment in Triton and calibrate its logits."""
        encoding = self._tokenizer.encode(text)
        inputs = [
            {"name": name, "shape": [1, len(data)], "datatype": "INT64", "data": data}
            for name, data in (
                ("input_ids", encoding.ids),
                ("attention_mask", encoding.attention_mask),
            )
        ]
        try:
            response = await self._client.post(
                f"{self._model_path}/infer",
                json={"inputs": inputs, "outputs": [{"name": "logits"}]},
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            LOGGER.warning(f"Triton inference failed: {exc}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Moderation model is unavailable",
            ) from exc

        logits = np.asarray(response.json()["outputs"][0]["data"], dtype=np.float32)
        margin = np.diff(logits).reshape(1, 1)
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
