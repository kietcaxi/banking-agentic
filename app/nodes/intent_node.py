"""
Intent Detection Node.

PDF: "This node must use the fine-tuned model obtained in Lab 2."

Hai chế độ:
  - remote (mặc định): Lab 2 model chạy trên Colab, expose qua Pinggy
                       → node gọi POST {INTENT_SERVER_URL}/predict
  - local            : load checkpoint trực tiếp (yêu cầu GPU + Unsloth).
                       Hữu ích nếu bạn chạy toàn bộ dự án trên 1 Colab.

Cả hai đều trả về `IntentResult` chuẩn.
"""

from __future__ import annotations

import logging
from typing import Optional

import requests

from app.core.schemas import IntentResult
from app.core.settings import settings

logger = logging.getLogger(__name__)


class IntentNode:
    def __init__(self, mode: Optional[str] = None) -> None:
        self.mode = (mode or settings.intent_mode).lower()
        self._local_classifier = None
        if self.mode == "local":
            self._init_local()

    def _init_local(self) -> None:
        """Lazy import vì Unsloth chỉ cài được trên GPU."""
        try:
            # Reuse class IntentClassification từ Lab 2.
            # Yêu cầu thư mục `scripts/` của Lab 2 nằm trên PYTHONPATH.
            from scripts.inference import IntentClassification  # type: ignore

            # Chấp nhận đường dẫn config YAML hoặc mặc định inference.yaml
            import os

            config_path = os.getenv("INTENT_CONFIG_PATH", "configs/inference.yaml")
            self._local_classifier = IntentClassification(config_path)
            logger.info("Loaded Lab 2 intent classifier locally.")
        except Exception as e:
            logger.exception("Cannot load local intent model: %s", e)
            raise

    # ---------- Public ----------
    def __call__(self, message: str) -> IntentResult:
        if self.mode == "local":
            return self._predict_local(message)
        return self._predict_remote(message)

    # ---------- Implementations ----------
    def _predict_remote(self, message: str) -> IntentResult:
        url = f"{settings.intent_server_url}/predict"
        try:
            resp = requests.post(
                url,
                json={"text": message},
                timeout=settings.intent_timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            return IntentResult(
                intent=data.get("intent", "unknown"),
                confidence=float(data.get("confidence", 0.0)),
                raw_output=data.get("raw_output"),
            )
        except Exception as e:
            logger.exception("Intent remote call failed: %s", e)
            return IntentResult(
                intent="unknown",
                confidence=0.0,
                raw_output=f"error: {e}",
            )

    def _predict_local(self, message: str) -> IntentResult:
        assert self._local_classifier is not None
        label = self._local_classifier(message)
        # Lab 2 không trả confidence → heuristic theo có khớp danh sách không
        if label in settings.intent_labels:
            confidence = 0.95
        else:
            confidence = 0.30
        return IntentResult(intent=label, confidence=confidence, raw_output=label)
